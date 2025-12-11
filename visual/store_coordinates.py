"""Store UMAP coordinates to database.

This script saves computed UMAP coordinates from a numpy file or recomputes them
and stores them in the PostgreSQL database.

Usage:
    uv run python visual/store_coordinates.py [options]

Examples:
    # Store coordinates from file
    uv run python visual/store_coordinates.py --from-file visual/coordinates.npy

    # Recompute and store coordinates
    uv run python visual/store_coordinates.py --recompute --save-model

    # Compute edges after storing coordinates
    uv run python visual/store_coordinates.py --from-file visual/coordinates.npy --compute-edges

    # Run incremental update for new documents
    uv run python visual/store_coordinates.py --incremental
"""

import argparse
import sys
from pathlib import Path

import numpy as np

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from visual.coordinate_store import CoordinateStore
from visual.db_schema import get_schema_status, run_migrations
from visual.edge_calculator import EdgeCalculator
from visual.incremental_updater import IncrementalUpdater, check_model_exists
from visual.umap_reducer import UMAPReducer


def load_coordinates_from_file(filepath: Path) -> tuple[list[int], np.ndarray]:
    """Load coordinates and corresponding document IDs.

    Note: This assumes coordinates were computed in document ID order.
    We load document IDs from database to match.

    Args:
        filepath: Path to numpy file with coordinates.

    Returns:
        Tuple of (document_ids, coordinates).
    """
    coordinates = np.load(filepath)
    print(f"   ✓ Loaded coordinates with shape: {coordinates.shape}")

    # Load matching document IDs from database
    reducer = UMAPReducer()
    reducer.connect()
    try:
        doc_ids, _ = reducer.load_embeddings_batch()
        print(f"   ✓ Loaded {len(doc_ids)} document IDs")

        if len(doc_ids) != len(coordinates):
            raise ValueError(
                f"Mismatch: {len(doc_ids)} documents vs {len(coordinates)} coordinates"
            )

        return doc_ids, coordinates
    finally:
        reducer.close()


def recompute_coordinates(
    save_model: bool = False,
    model_path: Path | None = None,
) -> tuple[list[int], np.ndarray]:
    """Recompute UMAP coordinates from database embeddings.

    Args:
        save_model: Whether to save the UMAP model for incremental updates.
        model_path: Path to save model file.

    Returns:
        Tuple of (document_ids, coordinates).
    """
    reducer = UMAPReducer(
        n_components=2,
        n_neighbors=15,
        min_dist=0.1,
        metric="cosine",
        random_state=42,
    )

    reducer.connect()
    try:
        print("   Loading embeddings from database...")
        doc_ids, embeddings = reducer.load_embeddings_batch()
        print(f"   ✓ Loaded {len(doc_ids)} embeddings")

        print("   Computing UMAP coordinates...")
        coordinates = reducer.fit_transform(embeddings)
        print(f"   ✓ Computed coordinates with shape: {coordinates.shape}")

        if save_model:
            if model_path is None:
                model_path = Path(__file__).parent / "models" / "umap_model.joblib"
            reducer.save_model(model_path)
            print(f"   ✓ Saved UMAP model to: {model_path}")

        return doc_ids, coordinates
    finally:
        reducer.close()


def main():
    """Main execution function."""
    parser = argparse.ArgumentParser(
        description="Store UMAP coordinates to database",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )

    # Input options (mutually exclusive)
    input_group = parser.add_mutually_exclusive_group()
    input_group.add_argument(
        "--from-file",
        type=Path,
        help="Load coordinates from numpy file",
    )
    input_group.add_argument(
        "--recompute",
        action="store_true",
        help="Recompute coordinates from embeddings",
    )
    input_group.add_argument(
        "--incremental",
        action="store_true",
        help="Run incremental update for new documents only",
    )

    # Model options
    parser.add_argument(
        "--save-model",
        action="store_true",
        help="Save UMAP model for incremental updates (only with --recompute)",
    )
    parser.add_argument(
        "--model-path",
        type=Path,
        default=Path(__file__).parent / "models" / "umap_model.joblib",
        help="Path to UMAP model file",
    )

    # Edge options
    parser.add_argument(
        "--compute-edges",
        action="store_true",
        help="Compute K-NN edges after storing coordinates",
    )
    parser.add_argument(
        "--k-neighbors",
        type=int,
        default=5,
        help="Number of nearest neighbors for edge computation (default: 5)",
    )

    # Migration options
    parser.add_argument(
        "--run-migrations",
        action="store_true",
        help="Run schema migrations before storing",
    )
    parser.add_argument(
        "--status-only",
        action="store_true",
        help="Only show schema status, don't store anything",
    )

    args = parser.parse_args()

    print("=" * 70)
    print("Store UMAP Coordinates to Database")
    print("=" * 70)

    # Show or check status
    print("\n1. Checking schema status...")
    status = get_schema_status()

    if args.status_only:
        print("\nSchema Status:")
        for key, value in status.items():
            print(f"  {key}: {value}")
        return 0

    # Run migrations if needed
    if args.run_migrations or not all(status["coordinate_columns"].values()):
        print("\n2. Running schema migrations...")
        results = run_migrations()
        print(f"   Coordinate columns: {results['coordinate_columns']}")
        print(f"   Edges table: {results['edges_table']}")
    else:
        print("   ✓ Schema is up to date")

    # Handle incremental update mode
    if args.incremental:
        print("\n3. Running incremental update...")
        if not check_model_exists(args.model_path):
            print(f"   ✗ UMAP model not found: {args.model_path}")
            print("   Run with --recompute --save-model first to create the model")
            return 1

        updater = IncrementalUpdater(model_path=args.model_path)
        try:
            results = updater.run_incremental_update(
                compute_edges=args.compute_edges,
                k_neighbors=args.k_neighbors,
            )
            print(f"   ✓ Found {results['new_documents_found']} new documents")
            print(f"   ✓ Computed {results['coordinates_computed']} coordinates")
            if args.compute_edges:
                print(f"   ✓ Created {results['edges_computed']} edges")
            if results["errors"]:
                print(f"   ⚠ Errors: {results['errors']}")
        finally:
            updater.close()

        print("\n" + "=" * 70)
        print("✓ Incremental update complete!")
        print("=" * 70)
        return 0

    # Load or recompute coordinates
    if args.from_file:
        print(f"\n3. Loading coordinates from file: {args.from_file}")
        if not args.from_file.exists():
            print(f"   ✗ File not found: {args.from_file}")
            return 1
        doc_ids, coordinates = load_coordinates_from_file(args.from_file)

    elif args.recompute:
        print("\n3. Recomputing UMAP coordinates...")
        doc_ids, coordinates = recompute_coordinates(
            save_model=args.save_model,
            model_path=args.model_path,
        )

    else:
        # Default: try to load from default file location
        default_file = Path(__file__).parent / "coordinates.npy"
        if default_file.exists():
            print(f"\n3. Loading coordinates from default file: {default_file}")
            doc_ids, coordinates = load_coordinates_from_file(default_file)
        else:
            print("\n   ✗ No coordinates source specified")
            print(
                "   Use --from-file, --recompute, or ensure visual/coordinates.npy exists"
            )
            return 1

    # Validate coordinates
    print("\n4. Validating coordinates...")
    if np.any(np.isnan(coordinates)):
        print("   ✗ Coordinates contain NaN values")
        return 1
    if np.any(np.isinf(coordinates)):
        print("   ✗ Coordinates contain Inf values")
        return 1
    print(
        f"   ✓ X range: [{coordinates[:, 0].min():.4f}, {coordinates[:, 0].max():.4f}]"
    )
    print(
        f"   ✓ Y range: [{coordinates[:, 1].min():.4f}, {coordinates[:, 1].max():.4f}]"
    )

    # Store coordinates
    print("\n5. Storing coordinates to database...")
    with CoordinateStore() as store:
        saved = store.save_coordinates(doc_ids, coordinates)
        print(f"   ✓ Saved coordinates for {saved} documents")

        # Show stats
        stats = store.get_coordinate_stats()
        print(f"   ✓ Total documents: {stats['total_documents']}")
        print(f"   ✓ Documents with coordinates: {stats['documents_with_coords']}")

    # Compute edges if requested
    if args.compute_edges:
        print(f"\n6. Computing K-NN edges (k={args.k_neighbors})...")
        with EdgeCalculator() as calc:
            result = calc.compute_and_save_edges(
                k=args.k_neighbors,
                replace_existing=True,
            )
            print(f"   ✓ Computed {result['edges_computed']} edges")
            print(f"   ✓ Saved {result['edges_saved']} edges")

            # Show stats
            edge_stats = calc.get_edge_stats()
            print(f"   ✓ Unique source documents: {edge_stats['unique_sources']}")
            if edge_stats["similarity_range"]:
                print(
                    f"   ✓ Similarity range: "
                    f"[{edge_stats['similarity_range'][0]:.4f}, "
                    f"{edge_stats['similarity_range'][1]:.4f}]"
                )

    print("\n" + "=" * 70)
    print("✓ Successfully stored coordinates to database!")
    print("=" * 70)

    # Final status
    print("\nFinal Status:")
    final_status = get_schema_status()
    print(
        f"  Documents with coordinates: {final_status['documents_with_coords']}/{final_status['total_documents']}"
    )
    print(f"  Total edges: {final_status['total_edges']}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
