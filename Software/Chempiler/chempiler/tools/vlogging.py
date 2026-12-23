"""
This file contains all utilities required to record webcam videos at variable
frame rates, with time stamp, and the current INFO level log message overlaid.
"""

import logging
import queue
import time
import os

import cv2


def _wrap_text_to_width(
    text: str, font_face, font_scale: float, thickness: int, max_width: int
):
    if not text:
        return []
    words = text.split()
    lines = []
    current = ""
    for w in words:
        candidate = w if current == "" else current + " " + w
        width = cv2.getTextSize(candidate, font_face, font_scale, thickness)[0][0]
        if width <= max_width:
            current = candidate
        else:
            if current:
                lines.append(current)
            current = w
    if current:
        lines.append(current)
    return lines


class VlogHandler(logging.Handler):
    """
    Logging module handler class. Inherits directly from the logging.Handler
    prototype, as no fancy stuff is required.
    """

    def __init__(self, queue=None):
        """
        Initialize the handler.

        Args:
            queue (queue.Queue): A queue object shared with the video recording
            process.
        """
        super().__init__()
        if queue:
            self.queue = queue
        else:
            raise Exception("ERROR: No queue object supplied!")

    def flush(self):
        """
        Empties the queue by popping all items until it's empty.
        """
        self.acquire()
        try:
            while not self.queue.empty():
                self.queue.get()
        finally:
            self.release()

    def emit(self, record):
        """
        Emit a record.

        If a formatter is specified, it is used to format the record.
        The record is then put into the queue.
        """
        try:
            msg = self.format(record)
            # print("Logger {0} is enqueuing \"{1}\"".format(self.name, msg))
            self.queue.put(msg)

        except Exception:
            self.handleError(record)


class RecordingSpeedFilter(logging.Filter):
    """
    Logging filter that only allows messages with logging level 5 to be passed
    on. Used for controlling video recording speed.
    """

    def filter(self, record):  # noqa: A003
        return record.levelno == 5


def _initialize_camera(camera_id, resolution):
    """
    Attempts to initialize the camera with robust settings, specifically for Logitech cameras.
    """
    logger = logging.getLogger(__name__)
    try:
        cap = cv2.VideoCapture(camera_id)
        # Crucial for Logitech cameras: Set MJPG format
        cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, resolution[0])
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, resolution[1])

        # Verify by reading a frame
        if cap.isOpened():
            ret, _ = cap.read()
            if ret:
                logger.info(f"Camera {camera_id} initialized successfully.")
                return cap
            else:
                logger.warning(
                    f"Camera {camera_id} opened but failed to read initial frame."
                )
        else:
            logger.warning(f"Camera {camera_id} failed to open.")

        cap.release()
        return None
    except Exception as e:
        logger.error(f"Exception during camera initialization: {e}")
        return None


def recording_worker(
    message_queue, recording_speed_queue, video_path, camera_id, status_queue=None
):
    """
    Worker process which records a video to a file at variable frame rate. The
    main loop grabs an image from the camera, overlays a time stamp and the most
    recent log message, and then waits the appropriate time until the next frame
    is due. Log messages and requests to change recording speed are passed via
    queues. This worker is meant to be run as an individual process to improve
    performance in cPython.

    Args:
        message_queue (queue.Queue): A queue object containing logging messages.
        recording_speed_queue (queue.Queue): A queue object containing requests
                                             to change frame rate.
        video_path (str): A path to the output video file.
        camera_id (int): The ID of the camera to use.
        status_queue (queue.Queue, optional): Queue to report initialization status ("OK" or "ERROR").
    """
    logger = logging.getLogger(__name__)

    # constants for easy maintenance
    # SMZ 1600 x 1200 for logitech camera, 1280, 720 for normal cameras
    resolution = (1280, 720)
    fps = 24
    time_per_frame = 1 / fps

    # start capture with robust initialization
    cap = _initialize_camera(camera_id, resolution)

    if cap is None:
        logger.error("Failed to initialize camera. Recording aborted.")
        if status_queue:
            status_queue.put("ERROR")
        return

    if status_queue:
        status_queue.put("OK")

    # start video writer
    fourcc = cv2.VideoWriter_fourcc(*"XVID")
    out = cv2.VideoWriter(video_path, fourcc, fps, resolution)

    # initialise working variables
    recording_speed = 1
    current_log_message = ""
    last_preview_time = 0
    consecutive_failures = 0
    MAX_CONSECUTIVE_FAILURES = 24 * 5  # ~5 seconds at 24fps

    # keep recording
    while True:
        try:
            if not cap.isOpened():
                logger.warning("Camera is not open. Attempting to re-initialize...")
                new_cap = _initialize_camera(camera_id, resolution)
                if new_cap:
                    cap = new_cap
                    consecutive_failures = 0
                    logger.info("Camera re-initialized successfully.")
                else:
                    logger.error("Camera re-initialization failed.")
                    time.sleep(1)  # Wait a bit before retrying
                    consecutive_failures += 24  # Penalize failure

            beginning_of_frame = time.time()
            ret, frame = cap.read()

            if not ret:
                consecutive_failures += 1
                logger.warning(
                    f"Frame read failed (ret=False). Camera open: {cap.isOpened()}. Failures: {consecutive_failures}"
                )

                if consecutive_failures > MAX_CONSECUTIVE_FAILURES:
                    logger.error(
                        "Too many consecutive camera failures. Attempting reset."
                    )
                    cap.release()
                    # Next loop iteration will catch !cap.isOpened() and try to re-init

                # Wait a bit to avoid busy loop if camera is down
                time.sleep(0.1)

                # Check for stop signal even when failing
                if not recording_speed_queue.empty():
                    try:
                        cmd = recording_speed_queue.get_nowait()
                        if cmd == "stop":
                            break
                    except queue.Empty:
                        pass
                continue

            # Reset failures on success
            consecutive_failures = 0

            if ret:
                # create and format time stamp
                timestamp = time.localtime(beginning_of_frame)
                timestamp_pretty_print = time.strftime("%Y-%m-%d %H:%M:%S", timestamp)
                if recording_speed == "pause":
                    timestamp_string = f"{timestamp_pretty_print} (paused)"
                else:
                    timestamp_string = f"{timestamp_pretty_print}\
 {recording_speed}X"

                # check if there is a new log message, if there's more than one
                # discard all but the most recent one
                while not message_queue.empty():
                    current_log_message = message_queue.get()

                # insert time stamp and log message as overlay
                cv2.putText(
                    frame,
                    timestamp_string,
                    (int(0.0078 * resolution[1]), int(0.916 * resolution[1])),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    1,
                    (0, 0, 0),
                    4,
                    cv2.LINE_AA,
                )
                # Borders to white letters
                cv2.putText(
                    frame,
                    timestamp_string,
                    (int(0.0078 * resolution[1]), int(0.916 * resolution[1])),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    1,
                    (255, 255, 255),
                    2,
                    cv2.LINE_AA,
                )
                cv2.putText(
                    frame,
                    timestamp_string,
                    (int(0.0078 * resolution[1]), int(0.916 * resolution[1])),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    1,
                    (255, 255, 255),
                    2,
                    cv2.LINE_AA,
                )

                # wrap and draw current log message at bottom
                x_start = int(0.0078 * resolution[1])
                y_base = int(0.986 * resolution[1])
                font_face = cv2.FONT_HERSHEY_SIMPLEX
                font_scale = 1
                thick_white = 2
                thick_black = 4
                right_margin = int(0.02 * resolution[0])
                max_width = resolution[0] - x_start - right_margin
                lines = _wrap_text_to_width(
                    current_log_message, font_face, font_scale, thick_white, max_width
                )
                max_lines = 3
                if len(lines) > max_lines:
                    # truncate and add ellipsis on the last line if needed
                    lines = lines[:max_lines]
                    last = lines[-1]
                    ellipsis = "..."
                    while (
                        cv2.getTextSize(
                            last + ellipsis, font_face, font_scale, thick_white
                        )[0][0]
                        > max_width
                        and last
                    ):
                        last = last[:-1]
                    lines[-1] = last + ellipsis
                line_height = (
                    cv2.getTextSize("Ag", font_face, font_scale, thick_white)[0][1] + 8
                )
                y_top = y_base - (len(lines) - 1) * line_height
                for i, line in enumerate(lines):
                    y = y_top + i * line_height
                    cv2.putText(
                        frame,
                        line,
                        (x_start, y),
                        font_face,
                        font_scale,
                        (0, 0, 0),
                        thick_black,
                        cv2.LINE_AA,
                    )
                    cv2.putText(
                        frame,
                        line,
                        (x_start, y),
                        font_face,
                        font_scale,
                        (255, 255, 255),
                        thick_white,
                        cv2.LINE_AA,
                    )
                out.write(frame)

                # Save live preview frame every 1 second
                if time.time() - last_preview_time > 1.0:
                    try:
                        preview_path = os.path.join(
                            os.path.dirname(video_path), "live_preview.jpg"
                        )
                        cv2.imwrite(preview_path, frame)
                        last_preview_time = time.time()
                    except Exception:
                        pass
            
            if recording_speed == "pause":
                # block until new recording speed requested
                recording_speed = recording_speed_queue.get()
            elif recording_speed == "stop":
                cap.release()
                out.release()
                cv2.destroyAllWindows()
                # terminate thread
                return 0
            else:  # recording speed is a number
                timeout = int(float(recording_speed)) * time_per_frame
                try:
                    recording_speed = recording_speed_queue.get(timeout=timeout)
                except queue.Empty:
                    continue

        except EOFError:
            cap.release()
            out.release()
            cv2.destroyAllWindows()
            return -1
        except Exception as e:
            logger.error(f"Unexpected error in recording loop: {e}")
            time.sleep(1) # Prevent tight loop on error
