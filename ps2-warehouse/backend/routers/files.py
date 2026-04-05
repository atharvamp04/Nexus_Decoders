from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pathlib import Path
import os
import cv2

router = APIRouter()

VIDEOS_DIR = Path(__file__).parent.parent.parent / "storage" / "videos"
CHALLANS_DIR = Path(__file__).parent.parent.parent / "storage" / "challans"


@router.get("/videos")
def list_videos():
    """
    List all available videos with their details
    """
    videos = []
    
    for video_file in VIDEOS_DIR.glob("*.mp4"):
        try:
            file_size = video_file.stat().st_size
            session_id = video_file.stem
            
            # Try to get video info
            video_info = {
                "session_id": session_id,
                "file_size_bytes": file_size,
                "file_size_mb": round(file_size / (1024 * 1024), 2),
                "file_path": str(video_file),
                "status": "unknown"
            }
            
            # Validate video
            if file_size == 0:
                video_info["status"] = "empty"
            elif file_size < 1024:
                video_info["status"] = "too_small"
            else:
                try:
                    cap = cv2.VideoCapture(str(video_file))
                    if cap.isOpened():
                        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
                        fps = cap.get(cv2.CAP_PROP_FPS)
                        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                        
                        video_info.update({
                            "frame_count": frame_count,
                            "fps": round(fps, 2),
                            "width": width,
                            "height": height,
                            "duration_seconds": round(frame_count / fps, 2) if fps > 0 else 0,
                            "status": "valid" if frame_count > 0 else "no_frames"
                        })
                    else:
                        video_info["status"] = "cannot_open"
                    cap.release()
                except Exception:
                    video_info["status"] = "validation_error"
            
            videos.append(video_info)
            
        except Exception as e:
            videos.append({
                "session_id": video_file.stem,
                "status": "error",
                "error": str(e)
            })
    
    # Sort by session ID
    videos.sort(key=lambda x: int(x["session_id"]) if x["session_id"].isdigit() else 0)
    
    return {
        "total_videos": len(videos),
        "valid_videos": len([v for v in videos if v.get("status") == "valid"]),
        "videos": videos
    }


@router.get("/challan/{session_id}")
def download_challan(session_id: int):
    path = CHALLANS_DIR / f"{session_id}.pdf"
    if not path.exists():
        raise HTTPException(status_code=404, detail="Challan not found")
    return FileResponse(
        path=str(path),
        media_type="application/pdf",
        filename=f"challan_session_{session_id}.pdf"
    )


@router.get("/video/{session_id}")
def stream_video(session_id: int):
    path = VIDEOS_DIR / f"{session_id}.mp4"
    if not path.exists():
        raise HTTPException(status_code=404, detail=f"Video not found for session {session_id}")
    
    # Check if file has content (not corrupted)
    file_size = path.stat().st_size
    if file_size == 0:
        raise HTTPException(
            status_code=422, 
            detail=f"Video file for session {session_id} is empty (0 bytes). Recording may have failed."
        )
    elif file_size < 1024:  # Less than 1KB is likely corrupted
        raise HTTPException(
            status_code=422, 
            detail=f"Video file for session {session_id} is too small ({file_size} bytes), likely corrupted"
        )
    
    # Additional validation: try to open the video file
    try:
        import cv2
        cap = cv2.VideoCapture(str(path))
        if not cap.isOpened():
            cap.release()
            raise HTTPException(
                status_code=422, 
                detail=f"Video file for session {session_id} cannot be opened, may be corrupted"
            )
        
        # Check if video has frames
        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        cap.release()
        
        if frame_count == 0:
            raise HTTPException(
                status_code=422, 
                detail=f"Video file for session {session_id} has no frames, recording failed"
            )
            
    except ImportError:
        # OpenCV not available, skip validation
        pass
    except Exception as e:
        raise HTTPException(
            status_code=422, 
            detail=f"Video validation failed for session {session_id}: {str(e)}"
        )
    
    return FileResponse(
        path=str(path),
        media_type="video/mp4",
        filename=f"session_{session_id}.mp4",
        headers={
            "Accept-Ranges": "bytes",  # Required for seek support in browser
            "Content-Disposition": f"inline; filename=\"session_{session_id}.mp4\"",  # Inline display
            "Cache-Control": "public, max-age=3600",  # Cache for 1 hour
        }
    )
