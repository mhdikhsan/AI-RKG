from __future__ import annotations

import json
from pathlib import Path

import click
from llm_mitigation.env import load_env

from . import check as check_mod
from . import evaluate as evaluate_mod
from . import judge as judge_mod
from . import review as review_mod
from . import stages
from .core import APP, ARCH, Vocab, judge_cfg, load_cfg, stage_cfg
from .fake import get_provider

STAGES = click.Choice(["profile", "abstract"])


@click.group()
@click.option("--config", "config_path", type=click.Path(exists=True, dir_okay=False), default=None,
              help="config.yaml (default: the one next to this package)")
@click.option("--model", default=None, help="use this model for every stage instead of model.profile, model.abstract and model.judge")
@click.option("--source", type=click.Choice(["aiid", "avid"]), default=None,
              help="only this source (default: scope.sources in config.yaml)")
@click.option("--record-class", "record_classes", multiple=True,
              help="AVID record classes to use, repeatable (default: scope.avid_record_classes)")
@click.option("--per-source", "per_source", multiple=True, metavar="SOURCE=N",
              help="take N incidents of a source or subset (aiid, avid, aiid-gmf, aiid-nogmf), repeatable, "
                   "e.g. --per-source aiid-gmf=80 --per-source aiid-nogmf=80 --per-source avid=40")
@click.option("--out", "out_dir", type=click.Path(file_okay=False), default=None,
              help="trial run: write to DIR/output and DIR/staging instead of the configured folders")
@click.option("--replay", is_flag=True, help="answer from the cache only; stop at the first cache miss (no API key, no cost)")
@click.pass_context
def main(ctx, config_path, model, source, record_classes, per_source, out_dir, replay):
    load_env()
    ctx.obj = load_cfg(config_path, {"model": model})
    ctx.obj["replay"] = replay
    if out_dir:
        root = Path(out_dir).resolve()
        ctx.obj["paths"].update({"output_dir": str(root / "output"), "accepted_dir": str(root / "staging")})
    if source:
        ctx.obj["scope"]["sources"] = [source]
    if record_classes:
        ctx.obj["scope"]["avid_record_classes"] = list(record_classes)
    if per_source:
        per = {}
        for item in per_source:
            src, _, n = item.partition("=")
            if src not in stages.SUBSETS or not n.isdigit():
                raise click.BadParameter(f"{item!r}: expected SOURCE=N with SOURCE one of {', '.join(stages.SUBSETS)}",
                                         param_hint="--per-source")
            per[src] = int(n)
        ctx.obj["scope"]["sources"] = sorted({k.split("-")[0] for k in per})
        ctx.obj["scope"]["per_source"] = per


@main.command()
@click.option("--stage", type=STAGES, default="profile")
@click.option("--limit", type=int, default=None, help="only the first N incidents (profile) or groups (abstract)")
@click.pass_obj
def estimate(cfg, stage, limit):
    click.echo(json.dumps(stages.estimate(cfg, Vocab(), stage, limit), indent=2))


@main.command()
@click.option("--stage", type=STAGES, required=True)
@click.option("--dry-run", is_flag=True, help="render prompts to output/prompts_preview/<stage>/ without any API call")
@click.option("--limit", type=int, default=None)
@click.pass_obj
def run(cfg, stage, dry_run, limit):
    vocab = Vocab()
    if dry_run:
        n = stages.dry_run(cfg, vocab, stage, limit)
        click.echo(f"dry run: {n} prompts written to {Path(cfg.path('output_dir')) / 'prompts_preview' / stage}")
        return
    provider = get_provider(stage_cfg(cfg, stage))  
    fn = stages.run_profiles if stage == "profile" else stages.run_motifs
    click.echo(f"run {stage}: {json.dumps(fn(cfg, provider, vocab, limit, log=click.echo), sort_keys=True)}")


@main.command()
@click.pass_obj
def group(cfg):
    rows = stages.group_profiles(cfg)
    for level in (ARCH, APP):
        lv = [r for r in rows if r["motif_level"] == level]
        kept = [r for r in lv if r["sent_to_llm"] == "yes"]
        hidden = [r for r in lv if r["sent_to_llm"].startswith("no (rejected")]
        acc = [r for r in lv if r["sent_to_llm"] == "no (already accepted)"]
        click.echo(f"group: {level}: {len(lv)} groups, {len(kept)} sent to the LLM"
                   + (f", {len(acc)} already accepted" if acc else "")
                   + (f", {len(hidden)} rejected before without new incidents" if hidden else ""))


@main.command()
@click.pass_obj
def check(cfg):
    click.echo(f"check: {json.dumps(check_mod.run_check(cfg))}")


@main.command("judge-systems", help="J1: a judge model checks every extracted AI system against its incident record.")
@click.option("--limit", type=int, default=None, help="only the first N systems")
@click.pass_obj
def judge_systems(cfg, limit):
    provider = get_provider(stage_cfg(cfg, "judge_systems"))
    click.echo(f"judge-systems: {json.dumps(judge_mod.run_judge_systems(cfg, provider, limit, log=click.echo), sort_keys=True)}")


@main.command("judge-motifs", help="J2: a judge model checks every candidate motif against the acceptance criteria.")
@click.option("--limit", type=int, default=None, help="only the first N candidates")
@click.pass_obj
def judge_motifs(cfg, limit):
    provider = get_provider(stage_cfg(cfg, "judge"))
    res = judge_mod.run_judge_motifs(cfg, provider, Vocab(), limit, log=click.echo)
    click.echo(f"judge-motifs: {json.dumps(res, sort_keys=True)}")


WHAT = click.option("--what", type=click.Choice(["systems", "motifs"]), required=True)


@main.command("judge-export", help="Write the judge prompts as batches for an agent (judge.provider: answers).")
@WHAT
@click.option("--batch-size", type=int, default=30)
@click.pass_obj
def judge_export(cfg, what, batch_size):
    click.echo(json.dumps(judge_mod.export_prompts(cfg, what, batch_size, Vocab())))


@main.command("judge-collect", help="Check one answer file of an agent and keep its valid answers.")
@WHAT
@click.option("--file", "path", type=click.Path(exists=True, dir_okay=False), required=True)
@click.pass_obj
def judge_collect(cfg, what, path):
    click.echo(json.dumps(judge_mod.collect_answers(cfg, what, Path(path), Vocab()), indent=1))


@main.command("audit-sample", help="Blind sheets for people: a seeded sample of judged systems or motifs.")
@WHAT
@click.option("--reviewer", "reviewers", multiple=True, required=True, help="one sheet per reviewer; repeat")
@click.pass_obj
def audit_sample(cfg, what, reviewers):
    click.echo(json.dumps(judge_mod.audit_sample(cfg, what, list(reviewers)), indent=2))


@main.command("audit-compare", help="Agreement between the people and with the judge on the audit sample.")
@WHAT
@click.option("--sheet", "sheets", type=click.Path(exists=True, dir_okay=False), multiple=True, required=True)
@click.pass_obj
def audit_compare(cfg, what, sheets):
    click.echo(json.dumps(judge_mod.audit_compare(cfg, what, [Path(s) for s in sheets]), indent=2))


@main.command(help="Ground-truth evaluation: motif detections on held-out test incidents against their MIT labels.")
@click.option("--accepted", "accepted_only", is_flag=True, help="evaluate the accepted motifs (default: all candidates)")
@click.pass_obj
def evaluate(cfg, accepted_only):
    click.echo(json.dumps(evaluate_mod.run_evaluate(cfg, accepted_only=accepted_only), indent=2))


@main.command("export-systems", help="All profiled incidents as AI systems + workflows (not reviewed, not in the KG).")
@click.pass_obj
def export_systems(cfg):
    click.echo(f"systems: {check_mod.export_systems(cfg)}")


@main.command("review-export")
@click.option("--xlsx", is_flag=True, help="write an .xlsx sheet (with an accept/reject dropdown)")
@click.option("--force", is_flag=True, help="overwrite a sheet that already holds decisions")
@click.option("--reviewer", default=None,
              help="write this reviewer's own sheet, output/review/review_sheet_<name>.csv, with the reviewer column filled")
@click.option("--include-accepted", is_flag=True,
              help="also list every motif in the KG (active or deprecated): accept = keep or reinstate, reject = deprecate")
@click.pass_obj
def review_export(cfg, xlsx, force, reviewer, include_accepted):
    click.echo(f"review sheet: {review_mod.export(cfg, xlsx=xlsx, force=force, reviewer=reviewer, include_accepted=include_accepted)}")


REVIEWS = click.option("--review", "review_paths", type=click.Path(exists=True, dir_okay=False), multiple=True,
                       required=True, help="a filled review sheet; repeat for several reviewers")


@main.command("review-status")
@REVIEWS
@click.pass_obj
def review_status(cfg, review_paths):
    click.echo(json.dumps(review_mod.status(cfg, [Path(p) for p in review_paths]), indent=2))


@main.command()
@REVIEWS
@click.option("--adjudication", type=click.Path(dir_okay=False), default=None,
              help="adjudicated conflicts (default: output/review/adjudication.csv, written by review-status/apply)")
@click.pass_obj
def apply(cfg, review_paths, adjudication):
    res = review_mod.apply(cfg, [Path(p) for p in review_paths], adjudication=Path(adjudication) if adjudication else None)
    click.echo(f"apply: {json.dumps(res)}")


@main.command("all")
@click.option("--limit", type=int, default=None, help="only the first N incidents")
@click.option("--yes", is_flag=True, help="do not ask before calling the API")
@click.pass_context
def all_(ctx, limit, yes):
    cfg, vocab = ctx.obj, Vocab()
    for stage in ("profile", "abstract"):
        if stage == "abstract":
            if judge_cfg(cfg)["systems"]:
                ctx.invoke(judge_systems, limit=None)
            ctx.invoke(group)
        e = stages.estimate(cfg, vocab, stage, limit if stage == "profile" else None)
        click.echo(json.dumps(e, indent=2))
        if e["calls"] and not yes and cfg["provider"] != "fake" and not cfg.get("replay"):
            click.confirm(f"Stage {stage}: make {e['calls']} API calls with {e['model']} "
                          f"(about ${e['cost_usd_configured_model']})?", abort=True)
        provider = get_provider(stage_cfg(cfg, stage))  
        fn = stages.run_profiles if stage == "profile" else stages.run_motifs
        click.echo(f"run {stage}: {json.dumps(fn(cfg, provider, vocab, limit if stage == 'profile' else None, log=click.echo))}")
    ctx.invoke(check)
    if "prompt_judge_motif" in cfg["paths"]:
        ctx.invoke(judge_motifs, limit=None)
    ctx.invoke(review_export, xlsx=False, force=False, reviewer=None)


if __name__ == "__main__":
    main()
