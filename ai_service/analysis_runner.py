import sys
from pathlib import Path

from tendervision import cli, pipeline
from tendervision.report import build_matrix


def run_analysis(workspace, expediente):

    pipeline.ONLY = {expediente}
    pipeline._CACHE.clear()

    cli.ROOT = workspace

    requirements, pairs = cli.auto_requirements(expediente)

    config = dict(
        pipeline.SYSTEMS["TenderVision (Full)"],
        tau=0.6
    )

    predictions = pipeline.run_system(
        config,
        requirements,
        pairs,
        root=workspace
    )

    predictions = predictions.drop(columns=["gold"])

    matrix = build_matrix(predictions, requirements)

    output_dir = workspace / "outputs"
    output_dir.mkdir(parents=True, exist_ok=True)

    matrix.to_csv(
        output_dir / "matriz_verificacion.csv",
        index=False
    )


if __name__ == "__main__":

    workspace = Path(sys.argv[1]).resolve()
    expediente = sys.argv[2]

    run_analysis(workspace, expediente)