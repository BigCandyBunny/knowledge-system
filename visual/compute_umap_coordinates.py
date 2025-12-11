"""Compute UMAP coordinates for embeddings visualization.

This script loads embeddings from the database, fits a UMAP model,
and optionally saves the model for future incremental updates.

Usage:
    python compute_umap_coordinates.py [--save-model] [--model-path PATH] [--batch-size SIZE]

Example:
    python compute_umap_coordinates.py --save-model --model-path visual/models/umap_model.joblib
"""

import argparse
import sys
from pathlib import Path

import numpy as np

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from visual.umap_reducer import UMAPReducer


def main():
    """Main execution function."""
    parser = argparse.ArgumentParser(
        description="Compute UMAP coordinates for embeddings visualization"
    )
    parser.add_argument(
        "--save-model",
        action="store_true",
        help="Save UMAP model state for incremental updates",
    )
    parser.add_argument(
        "--model-path",
        type=Path,
        default=Path(__file__).parent / "models" / "umap_model.joblib",
        help="Path to save model file (default: visual/models/umap_model.joblib)",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=1000,
        help="Batch size for loading embeddings (default: 1000)",
    )
    parser.add_argument(
        "--output-path",
        type=Path,
        default=Path(__file__).parent / "coordinates.npy",
        help="Path to save coordinates array (default: visual/coordinates.npy)",
    )
    parser.add_argument(
        "--no-save-coords",
        action="store_true",
        help="Don't save coordinates to file (just compute them)",
    )

    args = parser.parse_args()

    print("=" * 70)
    print("UMAP Dimensionality Reduction for Embeddings Visualization")
    print("=" * 70)

    # Initialize UMAP reducer
    print("\n1. Initializing UMAP reducer...")
    reducer = UMAPReducer(
        n_components=2,
        n_neighbors=15,
        min_dist=0.1,
        metric="cosine",
        random_state=42,
    )

    try:
        # Connect to database
        print("2. Connecting to database...")
        reducer.connect()

        # Load embeddings
        print(f"3. Loading embeddings in batches of {args.batch_size}...")
        document_ids, embeddings = reducer.load_embeddings_batch(
            batch_size=args.batch_size
        )
        print(f"   ✓ Loaded {len(document_ids)} embeddings")
        print(f"   ✓ Embedding shape: {embeddings.shape}")

        # Fit UMAP and compute coordinates
        print("\n4. Fitting UMAP model and computing 2D coordinates...")
        coordinates = reducer.fit_transform(embeddings)
        print(f"   ✓ Computed coordinates shape: {coordinates.shape}")

        # Validate coordinates
        print("\n5. Validating coordinates...")
        if np.any(np.isnan(coordinates)):
            print("   ⚠ Warning: NaN values detected in coordinates")
        if np.any(np.isinf(coordinates)):
            print("   ⚠ Warning: Inf values detected in coordinates")

        # Print coordinate statistics
        print(
            f"   ✓ X range: [{coordinates[:, 0].min():.4f}, {coordinates[:, 0].max():.4f}]"
        )
        print(
            f"   ✓ Y range: [{coordinates[:, 1].min():.4f}, {coordinates[:, 1].max():.4f}]"
        )
        print(
            f"   ✓ X mean: {coordinates[:, 0].mean():.4f}, std: {coordinates[:, 0].std():.4f}"
        )
        print(
            f"   ✓ Y mean: {coordinates[:, 1].mean():.4f}, std: {coordinates[:, 1].std():.4f}"
        )

        # Save coordinates
        if not args.no_save_coords:
            print(f"\n6. Saving coordinates to {args.output_path}...")
            args.output_path.parent.mkdir(parents=True, exist_ok=True)
            np.save(args.output_path, coordinates)
            print(f"   ✓ Saved coordinates")

        # Save model if requested
        if args.save_model:
            print(f"\n7. Saving UMAP model to {args.model_path}...")
            reducer.save_model(args.model_path)
            print(f"   ✓ Model saved for incremental updates")

        print("\n" + "=" * 70)
        print("✓ Successfully computed UMAP coordinates!")
        print("=" * 70)

        # Print summary
        print(f"\nSummary:")
        print(f"  - Documents processed: {len(document_ids)}")
        print(f"  - Coordinates computed: {coordinates.shape[0]}")
        if not args.no_save_coords:
            print(f"  - Coordinates saved to: {args.output_path}")
        if args.save_model:
            print(f"  - Model saved to: {args.model_path}")

    except Exception as e:
        print(f"\n✗ Error: {e}", file=sys.stderr)
        return 1

    finally:
        reducer.close()

    return 0


if __name__ == "__main__":
    sys.exit(main())
