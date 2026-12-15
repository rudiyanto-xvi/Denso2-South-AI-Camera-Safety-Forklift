import argparse
import shutil
from pathlib import Path

from ultralytics import YOLO


DEFAULT_MODEL = Path(__file__).resolve().with_name("best_3_west.pt")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Convert an Ultralytics YOLO .pt model to ONNX."
    )
    parser.add_argument(
        "model",
        nargs="?",
        type=Path,
        default=DEFAULT_MODEL,
        help=f"Path to the .pt model (default: {DEFAULT_MODEL})",
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="Optional destination for the exported .onnx file.",
    )
    parser.add_argument(
        "--imgsz",
        type=int,
        default=640,
        help="Inference image size in pixels (default: 640).",
    )
    parser.add_argument(
        "--opset",
        type=int,
        help="ONNX opset version; Ultralytics chooses its default if omitted.",
    )
    parser.add_argument(
        "--dynamic",
        action="store_true",
        help="Enable dynamic batch and image dimensions.",
    )
    parser.add_argument(
        "--simplify",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Simplify the exported ONNX graph (default: enabled).",
    )
    args = parser.parse_args()

    if not args.model.is_file():
        parser.error(f"Model file not found: {args.model}")
    if args.model.suffix.lower() != ".pt":
        parser.error(f"Expected a .pt model file: {args.model}")
    if args.imgsz <= 0:
        parser.error("--imgsz must be greater than zero.")
    if args.opset is not None and args.opset <= 0:
        parser.error("--opset must be greater than zero.")
    if args.output is not None and args.output.suffix.lower() != ".onnx":
        parser.error("--output must use the .onnx extension.")

    return args


def main() -> None:
    args = parse_args()
    model = YOLO(str(args.model))

    export_options = {
        "format": "onnx",
        "imgsz": args.imgsz,
        "dynamic": args.dynamic,
        "simplify": args.simplify,
    }
    if args.opset is not None:
        export_options["opset"] = args.opset

    exported_path = Path(model.export(**export_options))
    if args.output is not None:
        output_path = args.output.resolve()
        output_path.parent.mkdir(parents=True, exist_ok=True)
        if exported_path.resolve() != output_path:
            shutil.copy2(exported_path, output_path)
        exported_path = output_path

    print(f"ONNX model saved to: {exported_path}")


if __name__ == "__main__":
    main()
