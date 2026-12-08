"""Run privacy-preserving Krowdly occupancy processing on a video source."""

import argparse
import os

from app.ai.detector import YoloByteTrackDetector
from app.ai.reporter import BackendOccupancyReporter
from app.ai.types import LineSpec
from app.ai.video import VideoProcessor


def parse_line(value: str, name: str, mode: str, inside_side: int) -> LineSpec:
    values = [float(part.strip()) for part in value.split(",")]
    if len(values) != 4 or any(value < 0 or value > 1 for value in values):
        raise argparse.ArgumentTypeError(
            "Lines must be x1,y1,x2,y2 using normalized 0..1 coordinates."
        )
    return LineSpec(*values, name=name, mode=mode, inside_side=inside_side)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Process an MP4 in memory and estimate business occupancy."
    )
    parser.add_argument(
        "--video",
        required=True,
        help="Path to an MP4 file or an RTSP/RTSPS camera URL",
    )
    parser.add_argument(
        "--model",
        default="yolo11s.pt",
        help="YOLO weights; yolo11s is the balanced accuracy/speed default.",
    )
    parser.add_argument("--capacity", type=int, required=True)
    parser.add_argument("--entry-line", default="0,0.45,1,0.45")
    parser.add_argument("--exit-line", default="0,0.75,1,0.75")
    parser.add_argument(
        "--entry-inside-side", type=int, choices=(-1, 1), default=1
    )
    parser.add_argument(
        "--exit-inside-side", type=int, choices=(-1, 1), default=-1
    )
    parser.add_argument(
        "--confidence",
        type=float,
        default=0.20,
        help="Minimum person confidence; lower values improve recall in crowds.",
    )
    parser.add_argument(
        "--image-size",
        type=int,
        default=960,
        help="YOLO inference size; larger values improve small-person detection.",
    )
    parser.add_argument(
        "--max-detections",
        type=int,
        default=1000,
        help="Maximum people detections per frame.",
    )
    parser.add_argument("--tracker-config", default=None)
    parser.add_argument("--device", default=None)
    parser.add_argument("--initial-occupancy", type=int, default=0)
    parser.add_argument(
        "--initialization-frames",
        type=int,
        default=30,
        help="Frames used to establish the starting crowd baseline.",
    )
    parser.add_argument(
        "--no-auto-initialize",
        action="store_true",
        help="Use --initial-occupancy instead of detecting a starting baseline.",
    )
    parser.add_argument("--manual-step", type=int, default=1)
    parser.add_argument(
        "--minimum-track-age",
        type=int,
        default=2,
        help="Frames a track must persist before it can change occupancy.",
    )
    parser.add_argument("--display", action="store_true")
    parser.add_argument("--report", action="store_true")
    parser.add_argument(
        "--backend-url",
        default=os.getenv(
            "KROWDLY_BACKEND_URL",
            os.getenv("CROWDCHECK_BACKEND_URL", "http://127.0.0.1:8000"),
        ),
    )
    parser.add_argument("--business-id", type=int)
    parser.add_argument("--camera-id", type=int)
    parser.add_argument(
        "--report-interval", type=float, default=15.0
    )
    return parser


def main() -> None:
    args = build_parser().parse_args()
    if args.report and not args.business_id:
        raise SystemExit("--business-id is required with --report")
    if args.report and not args.camera_id:
        raise SystemExit("--camera-id is required with --report")

    entry_line = parse_line(
        args.entry_line, "entry", "entry", args.entry_inside_side
    )
    exit_line = parse_line(
        args.exit_line, "exit", "exit", args.exit_inside_side
    )
    tracker = YoloByteTrackDetector(
        model_path=args.model,
        confidence=args.confidence,
        device=args.device,
        image_size=args.image_size,
        max_detections=args.max_detections,
        tracker_config=args.tracker_config,
    )

    reporter = None
    if args.report:
        access_token = os.getenv(
            "KROWDLY_ACCESS_TOKEN",
            os.getenv("CROWDCHECK_ACCESS_TOKEN"),
        )
        if not access_token:
            raise SystemExit(
                "Set KROWDLY_ACCESS_TOKEN in the backend worker environment."
            )
        reporter = BackendOccupancyReporter(
            backend_url=args.backend_url,
            business_id=args.business_id,
            access_token=access_token,
            camera_id=args.camera_id,
            timeout_seconds=10,
        )

    processor = VideoProcessor(
        video_path=args.video,
        tracker=tracker,
        entry_line=entry_line,
        exit_line=exit_line,
        capacity=args.capacity,
        initial_occupancy=args.initial_occupancy,
        reporter=reporter,
        report_interval_seconds=args.report_interval,
        display=args.display,
        manual_step=args.manual_step,
        auto_initialize_occupancy=(
            False if args.no_auto_initialize else None
        ),
        initialization_frames=args.initialization_frames,
        minimum_track_age_frames=args.minimum_track_age,
    )
    summary = processor.run()
    print(
        "Processed "
        f"{summary.frames_processed} frames; "
        f"final occupancy {summary.final_occupancy}; "
        f"maximum occupancy {summary.maximum_occupancy}; "
        f"camera {summary.camera_health}; "
        f"reports sent {summary.reports_sent}."
    )


if __name__ == "__main__":
    main()
