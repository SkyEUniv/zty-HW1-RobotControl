"""ForceCircle: run the four MuJoCo experiments, one experiment or the main demonstration."""

import argparse
import re
from control import ROOT
from study import FOLDERS, SimulationBank, plan, run_experiment


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument(
        "--exp",
        choices=["1", "2", "3", "4", "all"],
        help="1 strategy, 2 height, 3 gain, 4 friction",
    )
    group.add_argument("--study", action="store_true", help="run experiments 1 and 2")
    preview = parser.add_mutually_exclusive_group()
    preview.add_argument(
        "--view", action="store_true", help="replay experiment 1 in a window"
    )
    preview.add_argument(
        "--video",
        action="store_true",
        help="export all four experiments, or use --exp 1 --video for the short demo",
    )
    parser.add_argument(
        "--force", type=float, default=5.0, help="target normal force, N"
    )
    parser.add_argument(
        "--height", type=float, default=2.0, help="table lift, mm (experiments 1 and 3)"
    )
    parser.add_argument(
        "--gain",
        type=float,
        default=0.006,
        help="admittance gain (experiments 1, 2 and 4)",
    )
    parser.add_argument(
        "--out", metavar="LABEL", help="optional run label inside output/custom"
    )
    args = parser.parse_args(argv)
    if not (
        1 <= args.force <= 10 and 0 <= args.height <= 4 and 0.001 <= args.gain <= 0.012
    ):
        parser.error("Expected force 1..10 N, height 0..4 mm and gain 0.001..0.012.")
    if args.out is not None and not re.fullmatch("[a-zA-Z0-9_-]{1,48}", args.out):
        parser.error(
            "Use a label of 1 to 48 letters, digits, underscores or hyphens. No paths."
        )
    params = (args.force, args.height, args.gain)
    custom = params != (5.0, 2.0, 0.006)
    if args.study:
        chosen = [1, 2]
    elif args.exp == "all":
        chosen = list(FOLDERS)
    elif args.exp:
        chosen = [int(args.exp)]
    elif args.video:
        chosen = list(FOLDERS)
    elif args.view or custom:
        chosen = [1]
    else:
        chosen = list(FOLDERS)
    full_video = args.video and chosen == list(FOLDERS)
    if args.video and not full_video and chosen != [1]:
        parser.error(
            "Use --video for all four experiments, or --exp 1 --video for the short demo."
        )
    if full_video and custom:
        parser.error(
            "The full video uses the standard 5 N, 2 mm, 0.006 setup. For custom settings use --exp 1 --video."
        )
    if (args.video or args.view) and 1 not in chosen:
        parser.error("Video and viewer require experiment 1. Use --exp 1 or --exp all.")
    if args.height != 2 and not {1, 3}.intersection(chosen):
        parser.error(
            "Experiment 2 or 4 uses fixed table lift levels. Use --exp 1 or 3 to set height."
        )
    if args.gain != 0.006 and chosen == [3]:
        parser.error("Experiment 3 uses its own gain sweep. Use --exp 1 to set gain.")
    root = ROOT / "output"
    if custom or args.out:
        tag = args.out or "test"
        root = root / "custom" / f"{tag}_F{args.force}_H{args.height}_K{args.gain}"
    bank = SimulationBank()
    for n in chosen:
        run_experiment(bank, root, n, plan(n, *params))
    print(
        f"Completed {len(bank.logs)} distinct simulations. Output: {root}", flush=True
    )
    if full_video:
        from export_video import export

        export(root)
    elif args.view or args.video:
        from display import record, replay

        base, hybrid = [bank.get(c) for c in plan(1, *params)]
        if args.view:
            replay(bank.models[3], hybrid)
        else:
            video = root / FOLDERS[1] / "video"
            video.mkdir(parents=True, exist_ok=True)
            record(bank.models[3], base, hybrid, video)


if __name__ == "__main__":
    main()
