#!/usr/bin/env python3
"""Script to pre-download models for local video generation."""

import argparse
import logging
import os
import sys

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


def download_models(models: list[str] | None = None, cache_dir: str | None = None):
    """Download specified models to cache directory.

    Args:
        models: List of model IDs to download. If None, downloads all.
        cache_dir: Directory to cache models. Uses LOCAL_MODEL_PATH env var if not specified.
    """
    from app.services.local_generator import LocalVideoGenerator

    # Set cache directory
    if cache_dir:
        os.environ["LOCAL_MODEL_PATH"] = cache_dir

    logger.info("Initializing local generator...")
    generator = LocalVideoGenerator()

    logger.info(f"Device: {generator.device}")
    logger.info(f"Cache directory: {generator.model_cache_dir}")

    if models:
        logger.info(f"Downloading models: {models}")
    else:
        logger.info("Downloading all supported models...")
        models = None

    results = generator.download_models(models)

    # Print results
    logger.info("\n=== Download Results ===")
    for model_id, success in results.items():
        status = "✅ Success" if success else "❌ Failed"
        logger.info(f"  {model_id}: {status}")

    # Return exit code
    return 0 if all(results.values()) else 1


def list_models():
    """List all supported models."""
    from app.services.local_generator import LocalVideoGenerator

    generator = LocalVideoGenerator()
    models = generator.get_supported_models()

    print("\n=== Supported Models ===")
    for model in models:
        print(f"\n{model['id']}:")
        print(f"  Name: {model['name']}")
        print(f"  HuggingFace: {model['model_id']}")
        print(f"  Text-to-Video: {'✅' if model['supports_text_to_video'] else '❌'}")
        print(f"  Image-to-Video: {'✅' if model['supports_image_to_video'] else '❌'}")
        print(f"  Min VRAM: {model['min_vram_gb']} GB")
        print(f"  Description: {model['description']}")


def check_gpu():
    """Check GPU availability and specs."""
    import torch

    print("\n=== GPU Information ===")

    if torch.cuda.is_available():
        print(f"CUDA Available: ✅")
        print(f"CUDA Version: {torch.version.cuda}")
        print(f"GPU Count: {torch.cuda.device_count()}")

        for i in range(torch.cuda.device_count()):
            props = torch.cuda.get_device_properties(i)
            print(f"\nGPU {i}: {props.name}")
            print(f"  Total Memory: {props.total_memory / 1e9:.1f} GB")
            print(f"  Compute Capability: {props.major}.{props.minor}")
    elif hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
        print("MPS (Apple Silicon) Available: ✅")
    else:
        print("No GPU Available: ❌")
        print("Local generation will not be available.")


def main():
    parser = argparse.ArgumentParser(
        description="Download and manage local video generation models"
    )
    subparsers = parser.add_subparsers(dest="command", help="Commands")

    # Download command
    download_parser = subparsers.add_parser("download", help="Download models")
    download_parser.add_argument(
        "--models",
        "-m",
        nargs="+",
        choices=["stable-video-diffusion", "modelscope-text2video", "animatediff"],
        help="Specific models to download (default: all)",
    )
    download_parser.add_argument(
        "--cache-dir",
        "-c",
        help="Directory to cache models",
    )

    # List command
    subparsers.add_parser("list", help="List available models")

    # Check GPU command
    subparsers.add_parser("check-gpu", help="Check GPU availability")

    args = parser.parse_args()

    if args.command == "download":
        sys.exit(download_models(args.models, args.cache_dir))
    elif args.command == "list":
        list_models()
    elif args.command == "check-gpu":
        check_gpu()
    else:
        parser.print_help()


if __name__ == "__main__":
    main()

