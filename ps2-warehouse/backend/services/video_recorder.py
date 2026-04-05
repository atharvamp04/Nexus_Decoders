import cv2
from pathlib import Path
from datetime import datetime
import logging
import os

STORAGE_DIR = Path(__file__).parent.parent.parent / "storage" / "videos"
STORAGE_DIR.mkdir(parents=True, exist_ok=True)

logger = logging.getLogger(__name__)

# Global dict: session_id (int) -> cv2.VideoWriter instance
active_recorders: dict[int, cv2.VideoWriter] = {}


def start_recording(session_id: int, width: int = 640, height: int = 480, fps: float = 15.0) -> str:
    """
    Start an H.264 video recording for a session.
    Returns file path as a string.
    """
    output_path = str(STORAGE_DIR / f"{session_id}.mp4")
    
    # Remove any existing file
    if os.path.exists(output_path):
        os.remove(output_path)
        logger.info(f"Removed existing video file: {output_path}")
    
    # Try different codecs for compatibility
    codecs = [
        ("H264", cv2.VideoWriter_fourcc(*"H264")),  # H.264 - best compatibility
        ("XVID", cv2.VideoWriter_fourcc(*"XVID")),  # XVID - good fallback
        ("MJPG", cv2.VideoWriter_fourcc(*"MJPG")),  # MJPEG - very compatible
        ("MP4V", cv2.VideoWriter_fourcc(*"MP4V")),  # MP4V - last resort
        ("DIVX", cv2.VideoWriter_fourcc(*"DIVX")),  # DivX - compatible
    ]
    
    writer = None
    used_codec = None
    
    for codec_name, fourcc in codecs:
        try:
            writer = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
            if writer.isOpened():
                used_codec = codec_name
                logger.info(f"Using codec: {codec_name} for video recording")
                break
            else:
                logger.warning(f"Codec {codec_name} not available, trying next...")
                writer.release()
        except Exception as e:
            logger.warning(f"Error with codec {codec_name}: {str(e)}")
            if writer:
                writer.release()
            continue
    
    if not writer or not writer.isOpened():
        logger.error("No suitable video codec found, video recording will fail")
        return output_path  # Return path anyway to avoid breaking the system
    
    active_recorders[session_id] = writer
    logger.info(f"Video recording started for session {session_id} using {used_codec} codec")
    return output_path


def write_frame(session_id: int, frame) -> bool:
    """
    Write a frame to the video recording.
    Returns True if successful, False if failed.
    """
    writer = active_recorders.get(session_id)
    if not writer:
        logger.warning(f"No active recorder for session {session_id}")
        return False
    
    if not writer.isOpened():
        logger.warning(f"Video writer is not open for session {session_id}")
        return False
    
    try:
        writer.write(frame)
        return True
    except Exception as e:
        logger.error(f"Error writing frame for session {session_id}: {str(e)}")
        return False


def stop_recording(session_id: int, compress: bool = True, quality: str = "medium") -> str | None:
    """
    Finalize and release the VideoWriter for a session.
    Compresses the video before storing if compress=True.
    Returns the saved file path, or None if not found.
    """
    writer = active_recorders.pop(session_id, None)
    if not writer:
        logger.warning(f"No active writer found for session {session_id}")
        return None
    
    # Release the writer first
    writer.release()
    
    # Original video path
    original_path = str(STORAGE_DIR / f"{session_id}.mp4")
    
    # Check if file exists and has content
    if not os.path.exists(original_path):
        logger.error(f"Video file not created: {original_path}")
        return None
    
    file_size = os.path.getsize(original_path)
    if file_size < 1024:  # Less than 1KB is likely corrupted
        logger.error(f"Video file too small ({file_size} bytes), likely corrupted: {original_path}")
        # Don't delete the file, let the user investigate
        return original_path
    
    logger.info(f"Video recording stopped for session {session_id}, file size: {file_size/1024:.2f} KB")
    
    # Validate video file can be opened
    try:
        cap = cv2.VideoCapture(original_path)
        if not cap.isOpened():
            logger.error(f"Cannot open recorded video file: {original_path}")
            cap.release()
            return original_path
        
        # Get video info
        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        fps = cap.get(cv2.CAP_PROP_FPS)
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        
        cap.release()
        
        logger.info(f"Video validation: {frame_count} frames, {fps:.2f}fps, {width}x{height}")
        
        if frame_count == 0:
            logger.error(f"Video has no frames: {original_path}")
            return original_path
            
    except Exception as e:
        logger.error(f"Error validating video file: {str(e)}")
        return original_path
    
    if not compress:
        logger.info(f"Video compression disabled, storing original: {original_path}")
        return original_path
    
    try:
        # Import compressor here to avoid circular imports
        from services.video_compressor import video_compressor
        
        # Generate compressed video path
        compressed_path = str(STORAGE_DIR / f"{session_id}_compressed.mp4")
        
        logger.info(f"Compressing video for session {session_id} with {quality} quality")
        
        # Compress the video
        compression_success = video_compressor.compress_video(
            input_path=original_path,
            output_path=compressed_path,
            quality=quality
        )
        
        if compression_success:
            # Get file sizes for logging
            original_size = os.path.getsize(original_path) / (1024 * 1024)  # MB
            compressed_size = os.path.getsize(compressed_path) / (1024 * 1024)  # MB
            compression_ratio = (1 - compressed_size / original_size) * 100
            
            logger.info(f"Video compression successful for session {session_id}")
            logger.info(f"Original: {original_size:.2f} MB -> Compressed: {compressed_size:.2f} MB")
            logger.info(f"Compression ratio: {compression_ratio:.1f}%")
            
            # Remove original video to save space
            os.remove(original_path)
            
            # Rename compressed file to original name
            os.rename(compressed_path, original_path)
            
            return original_path
        else:
            logger.warning(f"Video compression failed for session {session_id}, storing original")
            return original_path
            
    except Exception as e:
        logger.error(f"Error during video compression for session {session_id}: {str(e)}")
        logger.info("Storing original uncompressed video")
        return original_path
