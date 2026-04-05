"""
Server-side detection runner for uploaded videos.
Processes video using YOLOv5 custom model, sends frames & counts via WebSocket infrastructure.
Auto-generates session IDs - no manual entry required.
"""
import cv2
import json
import numpy as np
import threading
import asyncio
import sys
import os
from pathlib import Path
from datetime import datetime
import uuid

# Windows compatibility fix
if sys.platform == 'win32':
    import pathlib
    from pathlib import Path
    class PosixPath(type(Path())):
        def __new__(cls, *args, **kwargs):
            return Path(*args, **kwargs)
    pathlib.PosixPath = PosixPath

# Add YOLOv5 to path - but don't add to sys.path to avoid conflicts
yolov5_path = Path(__file__).parent.parent.parent / "detection_engine" / "yolov5"
print(f"[DetectionRunner] YOLOv5 path: {yolov5_path}")
print(f"[DetectionRunner] YOLOv5 exists: {yolov5_path.exists()}")

from services.tracker import BoxTracker

# Import backend models FIRST to avoid conflicts
from sqlmodel import Session as DBSession
from database import engine as db_engine
from models import DetectionLog, Session as BackendSession
from services.video_recorder import active_recorders

# Import frontend clients from detection router
from routers.detection import frontend_clients

# Import YOLOv5 modules with fallback
YOLOV5_AVAILABLE = False
YOLOV5_NATIVE = False  # Track if native YOLOv5 is available
try:
    if yolov5_path.exists():
        # Use importlib to import YOLOv5 modules without sys.path modification
        import importlib.util
        
        # Load YOLOv5 modules directly
        models_spec = importlib.util.spec_from_file_location(
            "yolov5_models", yolov5_path / "models" / "experimental.py"
        )
        yolov5_models = importlib.util.module_from_spec(models_spec)
        models_spec.loader.exec_module(yolov5_models)
        
        utils_spec = importlib.util.spec_from_file_location(
            "yolov5_utils", yolov5_path / "utils" / "general.py"
        )
        yolov5_utils = importlib.util.module_from_spec(utils_spec)
        utils_spec.loader.exec_module(yolov5_utils)
        
        torch_utils_spec = importlib.util.spec_from_file_location(
            "yolov5_torch", yolov5_path / "utils" / "torch_utils.py"
        )
        yolov5_torch = importlib.util.module_from_spec(torch_utils_spec)
        torch_utils_spec.loader.exec_module(yolov5_torch)
        
        # Get the functions we need
        attempt_load = yolov5_models.attempt_load
        non_max_suppression = yolov5_utils.non_max_suppression
        scale_boxes = yolov5_utils.scale_boxes
        select_device = yolov5_torch.select_device
        
        YOLOV5_AVAILABLE = True
        YOLOV5_NATIVE = True
        print("[DetectionRunner] YOLOv5 modules loaded successfully")
    else:
        print("[DetectionRunner] YOLOv5 directory not found")
except ImportError as e:
    print(f"[DetectionRunner] YOLOv5 import error: {e}")
    print("[DetectionRunner] Falling back to ultralytics YOLO")
    try:
        from ultralytics import YOLO
        YOLOV5_AVAILABLE = True
        print("[DetectionRunner] Using ultralytics YOLO as fallback")
    except ImportError as e2:
        print(f"[DetectionRunner] Ultralytics YOLO also not available: {e2}")
        YOLOV5_AVAILABLE = False

# Track running detection tasks: session_id -> {"status": ..., "progress": ..., "count": ...}
detection_tasks: dict[int, dict] = {}


def create_auto_session() -> int:
    """Create a new session automatically and return its ID."""
    try:
        with DBSession(db_engine) as db:
            # Generate unique session name
            session_name = f"Auto Session {datetime.now().strftime('%Y%m%d_%H%M%S')}"
            
            # Create new session
            session = BackendSession(
                name=session_name,
                status="running",
                created_at=datetime.utcnow(),
                final_box_count=0
            )
            db.add(session)
            db.commit()
            db.refresh(session)
            
            print(f"[DetectionRunner] Auto-created session {session.id}: {session_name}")
            return session.id
    except Exception as e:
        print(f"[DetectionRunner] Error creating auto session: {e}")
        # Fallback: use a random number
        return hash(str(uuid.uuid4())) % 1000000


def run_detection_on_video(
    video_path: str,
    conf: float = 0.45,
    model_path: str = None,
    auto_session: bool = True,
    session_id: int = None,
):
    """
    Run optimized YOLOv5 detection on video file.
    Detects humans (outer boxes) and small boxes for counting.
    Optimized for 30+ FPS performance.
    Auto-generates session ID if not provided.
    """
    # Default model path
    if model_path is None:
        model_path = str(Path(__file__).parent.parent.parent / "detection_engine" / "box_detection.pt")
    
    print(f"[DetectionRunner] Using model: {model_path}")
    print(f"[DetectionRunner] Model exists: {Path(model_path).exists()}")
    
    # Auto-generate session ID if needed (do this first)
    if auto_session and session_id is None:
        session_id = create_auto_session()
    
    if session_id is None:
        print("[DetectionRunner] No session ID available")
        return None

    if not YOLOV5_AVAILABLE:
        detection_tasks[session_id] = {"status": "error", "error": "YOLOv5 not available"}
        return session_id  # Return session_id even if error

    detection_tasks[session_id] = {
        "status": "running",
        "progress": 0,
        "count": 0,
        "visible": 0,
        "total_frames": 0,
        "processed_frames": 0,
        "fps": 0,
        "humans": 0,
        "boxes": 0,
        "video_path": video_path,
    }

    def _run():
        try:
            import torch
            import time
            
            # Initialize variables
            count = 0
            visible = 0
            human_count = 0
            box_count = 0
            frame_idx = 0
            
            # Setup device
            if 'select_device' in globals():
                device = select_device('' if torch.cuda.is_available() else 'cpu')
            else:
                device = 'cuda' if torch.cuda.is_available() else 'cpu'
            
            # Load model based on available backend
            if YOLOV5_NATIVE:
                # YOLOv5 custom model
                model = attempt_load(model_path, device=device)
                model.eval()
                print(f"[DetectionRunner] Loaded YOLOv5 model: {model_path}")
            else:
                # Use the same approach as engine.py - just use ultralytics YOLO
                try:
                    model = YOLO(model_path)
                    print(f"[DetectionRunner] Loaded Ultralytics YOLO model: {model_path}")
                except Exception as e:
                    print(f"[DetectionRunner] Error loading model: {e}")
                    # Try with a standard YOLO model as fallback
                    try:
                        model = YOLO('yolov8n.pt')
                        print(f"[DetectionRunner] Loaded fallback YOLOv8n model")
                    except Exception as e2:
                        print(f"[DetectionRunner] All model loading attempts failed: {e2}")
                        detection_tasks[session_id]["status"] = "error"
                        detection_tasks[session_id]["error"] = f"Model loading failed: {e2}"
                        return
            
            # Apply optimizations
            imgsz = 256
            half = device != 'cpu' and device.type != 'cpu'
            if half and hasattr(model, 'half'):
                model.half()
            
            tracker = BoxTracker()

            cap = cv2.VideoCapture(video_path)
            if not cap.isOpened():
                detection_tasks[session_id]["status"] = "error"
                detection_tasks[session_id]["error"] = f"Cannot open video: {video_path}"
                return

            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
            detection_tasks[session_id]["total_frames"] = total_frames
            
            # FPS tracking
            last_time = time.time()
            fps_frame_count = 0
            current_fps = 0

            while cap.isOpened():
                action = detection_tasks[session_id].get("action", "run")
                if action == "stop":
                    break
                elif action == "pause":
                    time.sleep(0.5)
                    continue
                elif action == "reset":
                    cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                    tracker.reset()
                    frame_idx = 0
                    count = 0

                ret, frame = cap.read()
                if not ret:
                    break

                # Preprocess frame for YOLOv5
                img = cv2.resize(frame, (imgsz, imgsz))
                img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
                img = img.transpose(2, 0, 1)
                img = np.ascontiguousarray(img)
                img = torch.from_numpy(img).to(device)
                img = img.half() if half else img.float()
                img /= 255.0
                if img.ndimension() == 3:
                    img = img.unsqueeze(0)

                # Inference - handle both YOLOv5 and ultralytics
                with torch.no_grad():
                    if YOLOV5_NATIVE:
                        # YOLOv5 inference
                        pred = model(img)[0]
                        # NMS
                        pred = non_max_suppression(pred, conf, 0.45, classes=None, agnostic=False, max_det=100)
                    else:
                        # Ultralytics YOLO inference
                        results = model(img, conf=conf, verbose=False)
                        if results and len(results) > 0:
                            pred = results[0].boxes.data.cpu().numpy()
                        else:
                            pred = []

                # Process detections
                detections = []
                centroids = []
                human_count = 0
                box_count = 0

                def process_detection(x1, y1, x2, y2, cls_id):
                    nonlocal human_count, box_count, centroids
                    
                    # Calculate dimensions
                    width = x2 - x1
                    height = y2 - y1
                    area = width * height
                    cx, cy = (x1 + x2) / 2, (y1 + y2) / 2

                    # Calculate aspect ratio
                    aspect_ratio = width / height if height > 0 else 1.0

                    # STRICT BOX FILTERS - Reject surfaces, containers, sheets:
                    # 1. Aspect ratio: boxes are roughly square (0.5 to 2.0)
                    is_box_shape = 0.5 <= aspect_ratio <= 2.0

                    # 2. Area: Small to medium boxes only
                    is_box_size = 800 < area < 12000

                    # 3. Dimension limits: Reject very long/wide objects
                    is_reasonable_dim = width < 200 and height < 200

                    # 4. Edge density check: Boxes have 4 clear edges
                    edge_density = min(width, height) / max(width, height)
                    is_not_flat = edge_density > 0.4

                    if cls_id == 0:  # Person
                        human_count += 1
                    elif is_box_shape and is_box_size and is_reasonable_dim and is_not_flat:
                        # Valid small box - not a surface, container, or sheet
                        box_count += 1
                        centroids.append((cx, cy))

                if YOLOV5_NATIVE:
                    # YOLOv5 format
                    if pred is not None and len(pred) > 0 and pred[0] is not None and len(pred[0]) > 0:
                        det = pred[0]
                        # Scale to original frame
                        det[:, :4] = scale_boxes(img.shape[2:], det[:, :4], frame.shape).round()

                        for *xyxy, conf_val, cls in det.cpu().numpy():
                            x1, y1, x2, y2 = map(int, xyxy)
                            cls_id = int(cls)
                            process_detection(x1, y1, x2, y2, cls_id)
                else:
                    # Ultralytics format
                    if pred is not None and len(pred) > 0:
                        for detection in pred:
                            x1, y1, x2, y2, conf_val, cls_id = detection
                            x1, y1, x2, y2 = map(int, [x1, y1, x2, y2])
                            cls_id = int(cls_id)
                            process_detection(x1, y1, x2, y2, cls_id)

                # Update tracker
                count, visible = tracker.update(centroids, frame_idx)

                # FPS calculation
                fps_frame_count += 1
                current_time = time.time()
                if current_time - last_time >= 1.0:
                    current_fps = fps_frame_count
                    fps_frame_count = 0
                    last_time = current_time

                # Update progress
                frame_idx += 1
                progress = (frame_idx / total_frames) * 100
                detection_tasks[session_id].update({
                    "progress": progress,
                    "processed_frames": frame_idx,
                    "count": count,
                    "visible": visible,
                    "fps": current_fps,
                    "humans": human_count,
                    "boxes": box_count,
                })

                # Send frame and count data via WebSocket
                if session_id in frontend_clients:
                    loop = _get_or_create_event_loop()
                    
                    # Encode and send frame
                    _, frame_bytes = cv2.imencode('.jpg', frame)
                    for client in list(frontend_clients.get(session_id, [])):
                        try:
                            asyncio.run_coroutine_threadsafe(
                                client.send_bytes(frame_bytes.tobytes()), loop
                            )
                        except Exception:
                            pass

                    # Send count data as JSON
                    count_json = json.dumps({
                        "session_id": session_id,
                        "count": count,
                        "visible": visible,
                        "frame_idx": frame_idx,
                        "fps": current_fps,
                        "humans": human_count,
                        "boxes": box_count,
                    })
                    for client in list(frontend_clients.get(session_id, [])):
                        try:
                            asyncio.run_coroutine_threadsafe(
                                client.send_text(count_json), loop
                            )
                        except Exception:
                            pass

                # Write frame to video recording
                try:
                    from services.video_recorder import write_frame
                    write_frame(session_id, annotated_frame)
                except Exception as e:
                    print(f"Error writing frame to video: {e}")

                # Log to DB less frequently
                if frame_idx % 30 == 0:
                    try:
                        with DBSession(db_engine) as db:
                            log = DetectionLog(
                                session_id=session_id,
                                frame_index=frame_idx,
                                box_count=count,
                                visible_count=visible,
                            )
                            db.add(log)
                            db.commit()
                    except Exception:
                        pass

        except Exception as e:
            detection_tasks[session_id]["status"] = "error"
            detection_tasks[session_id]["error"] = str(e)
        finally:
            detection_tasks[session_id]["status"] = "completed"
            print(f"[DetectionRunner] Session {session_id} completed. Final count: {count}")
            
            # Final DB log and session finalization
            try:
                with DBSession(db_engine) as db:
                    log = DetectionLog(
                        session_id=session_id,
                        frame_index=frame_idx,
                        box_count=count,
                        visible_count=visible,
                    )
                    db.add(log)
                    db.commit()

                    # Auto-stop the session
                    session = db.get(BackendSession, session_id)
                    if session and session.status != "completed":
                        from services.video_recorder import stop_recording
                        from services.challan_gen import generate_challan

                        video_out = stop_recording(session_id, compress=True, quality="medium")
                        session.video_path = video_out
                        session.stopped_at = datetime.utcnow()
                        session.status = "completed"
                        session.final_box_count = count
                        db.add(session)
                        db.commit()
                        db.refresh(session)

                        challan_path = generate_challan(session)
                        session.challan_path = challan_path
                        db.add(session)
                        db.commit()
            except Exception as e:
                print(f"[DetectionRunner] Error finalizing session {session_id}: {e}")

    thread = threading.Thread(target=_run, daemon=True)
    thread.start()
    return session_id


def get_detection_status(session_id: int):
    """Get current detection status for a session."""
    return detection_tasks.get(session_id, {"status": "not_found"})


def stop_detection(session_id: int):
    """Stop detection for a session."""
    if session_id in detection_tasks:
        detection_tasks[session_id]["action"] = "stop"


def pause_detection(session_id: int):
    """Pause detection for a session."""
    if session_id in detection_tasks:
        detection_tasks[session_id]["action"] = "pause"


def resume_detection(session_id: int):
    """Resume detection for a session."""
    if session_id in detection_tasks:
        detection_tasks[session_id]["action"] = "run"


def reset_detection(session_id: int):
    """Reset detection for a session."""
    if session_id in detection_tasks:
        detection_tasks[session_id]["action"] = "reset"


def get_all_running_sessions():
    """Get all currently running detection sessions."""
    return {
        sid: info for sid, info in detection_tasks.items() 
        if info.get("status") == "running"
    }


# Store reference to the main asyncio event loop
_main_loop = None


def set_main_loop(loop):
    global _main_loop
    _main_loop = loop


def _get_or_create_event_loop():
    global _main_loop
    if _main_loop is not None:
        return _main_loop
    try:
        return asyncio.get_running_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        _main_loop = loop
        return loop
