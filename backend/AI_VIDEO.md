# Krowdly video monitoring

## Owner CCTV permission and connection model

Krowdly does not ask the browser to connect directly to a CCTV camera. A
business owner first registers the camera in the owner dashboard and grants
explicit permission for Krowdly to process it. The owner then runs the local
Krowdly worker on a computer that can reach the camera network.

The camera's RTSP address and password stay inside that local worker. They are
not stored in the website database, sent to the frontend, or included in the
occupancy API. The worker performs detection locally and reports only anonymous
metadata such as people count, capacity, crowd level, confidence, camera health,
and timestamp.

Raw frames and rendered previews never leave the worker. The API stores only the
anonymous occupancy metadata needed for the owner dashboard and aggregate
predictions; it does not store, stream, or expose camera footage.

The owner can revoke permission at any time. Revoking permission disables the
camera record and the worker must stop reporting for that camera.

The worker processes recorded MP4 files or an RTSP/RTSPS camera stream locally
in memory. It uses a pretrained
Ultralytics YOLO person detector with persistent ByteTrack IDs, then applies
virtual entry and exit lines to estimate occupancy.

## Install the optional AI runtime

From `backend/`:

```bash
source .venv/bin/activate
pip install -r requirements-ai.txt
```

The web API does not require these large AI packages to start. They are only
needed by the video worker. On the first run, Ultralytics also needs to
download the selected model weights (the default accuracy-first model is
`yolo11s.pt`); keep those weights on the worker machine and do not put them in the
frontend.

## Run an MP4

```bash
PYTHONPATH=. .venv/bin/python scripts/process_video.py \
  --video /absolute/path/to/business.mp4 \
  --capacity 60 \
  --display
```

## Run an RTSP CCTV stream

Run this only on a trusted computer that can reach the camera network. Keep the
camera URL and password in the worker environment or a local secret manager;
never paste them into the Krowdly website or commit them to source control.

```bash
export KROWDLY_CAMERA_URL='rtsp://camera-user:camera-password@192.168.1.50:554/stream'
export KROWDLY_ACCESS_TOKEN='owner-jwt-token'
PYTHONPATH=. .venv/bin/python scripts/process_video.py \
  --video "$KROWDLY_CAMERA_URL" \
  --capacity 60 \
  --business-id 123 \
  --camera-id 7 \
  --report
```

The worker keeps the stream local, runs YOLO and ByteTrack locally, and sends
anonymous occupancy snapshots to the backend at the configured report interval.
If the camera disconnects, the worker reports camera health instead of uploading
video frames.

The default balanced settings use `yolo11s.pt`, 960-pixel inference, a 0.20
person-confidence threshold, up to 1,000 detections per frame, and a ByteTrack
configuration with a longer lost-track buffer. Use
`--model yolo11n.pt --image-size 640` on slower computers when speed matters
more than detection accuracy.

For a faster CPU or a dense scene, validate the camera with a short local
recording before deployment. A larger model such as `yolo11m.pt` can improve
recall when the worker has enough GPU/CPU capacity, but no model can guarantee
accuracy without calibrating the camera angle, lighting, and line placement.

Occupancy events also require a track to persist for at least two frames. This
filters one-frame detector noise and short-lived ByteTrack IDs; adjust it with
`--minimum-track-age` only when the camera is very fast or the video is low
frame-rate.

The default lines are normalized to the video size:

- Entry line: `0,0.45,1,0.45`; people cross from above to below.
- Exit line: `0,0.75,1,0.75`; people cross from below to above.

Use `--entry-line` and `--exit-line` to adjust them. Each value is
`x1,y1,x2,y2` using normalized coordinates from `0` to `1`.

For a vertical doorway where the business is on the right side of the frame,
use the same doorway line for both directions and set the inside side to `-1`:

```bash
--entry-line 0.50,0.05,0.50,0.95 \
--exit-line 0.50,0.05,0.50,0.95 \
--entry-inside-side -1 \
--exit-inside-side -1
```

When `--display` is enabled, bounding boxes and lines are shown only in the
local OpenCV window. Press `q` or Escape to stop. Press `+` or `-` to apply a
manual occupancy correction, or `0` to reset occupancy to zero. No frame,
screenshot, or processed video is written.

By default, the first 30 frames establish the starting baseline. People
detected on the configured inside side are counted as already present, without
creating entry events. After that calibration window, new crossings increase
occupancy and departures decrease it. Use `--initialization-frames` to change
the calibration window, or `--no-auto-initialize --initial-occupancy N` when
the starting count is already known.

The automated test suite creates a temporary MP4 with deterministic entering
and leaving tracks, then deletes it. Use a real business recording next to
calibrate the two line positions and initial occupancy; no real CCTV recording
is committed to the repository.

## Report anonymous occupancy metadata

The worker can use the existing owner-authenticated occupancy API:

The worker accepts the new `KROWDLY_*` environment names. The previous
`CROWDCHECK_BACKEND_URL` and `CROWDCHECK_ACCESS_TOKEN` names remain accepted
as backward-compatible aliases for existing local worker installations.

```bash
export KROWDLY_ACCESS_TOKEN="owner-jwt-token"
PYTHONPATH=. .venv/bin/python scripts/process_video.py \
  --video /absolute/path/to/business.mp4 \
  --capacity 60 \
  --business-id 123 \
  --camera-id 7 \
  --report
```

The report contains only the business ID in the URL and timestamped metadata:
occupancy, capacity, crowd level, confidence score, camera health, and
`source=ai_video`. Waiting time remains `0` because this first engine does not
claim to calculate wait time.

## Important limitations

- Occlusion can cause a track to disappear or a person to be missed.
- Overlapping people may be detected as one person or several unstable tracks.
- Poor lighting, glare, and low video quality reduce confidence.
- Camera angle and line placement strongly affect entry/exit counts.
- A single-frame detection count is not occupancy; the engine uses persistent
  track IDs and line-crossing events.
- Initial occupancy must be supplied or corrected when the video starts with
  people already inside.
- RTSP connections depend on the camera model, network routing, codec, and line
  placement. Validate one camera on-site before rolling the worker out broadly.
