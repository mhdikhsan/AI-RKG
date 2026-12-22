from __future__ import annotations

import json
import os
from pathlib import Path

import click
from llm_mitigation.env import load_env

from . import stages
from .core import Vocab, load_cfg, stage_cfg
from .fake import get_provider

os.environ.setdefault("AIRKG_PIPELINE_CONFIG", "profile_kg/llm_profile/airkg_snapshot/pipeline.yaml")

STAGES = click.Choice(["profile"])


@click.group()
@click.option("--config", "config_path", type=click.Path(exists=True, dir_okay=False), default=None,
              help="run config (default: config_prompt_v2.yaml in this package)")
@click.option("--model", default=None, help="use this model instead of model.profile in the config")
@click.option("--source", type=click.Choice(["aiid", "avid"]), default=None,
              help="only this source (default: scope.sources in the config)")
@click.option("--record-class", "record_classes", multiple=True,
              help="AVID record classes to use, repeatable (default: scope.avid_record_classes)")
@click.option("--per-source", "per_source", multiple=True, metavar="SOURCE=N",
              help="take N incidents of a source or subset (aiid, avid, aiid-gmf, aiid-nogmf), repeatable, "
                   "e.g. --per-source aiid-gmf=80 --per-source aiid-nogmf=80 --per-source avid=40")
@click.option("--replay", is_flag=True, help="answer from the cache only; stop at the first cache miss (no API key, no cost)")
@click.pass_context
def main(ctx, config_path, model, source, record_classes, per_source, replay):
    load_env()
    ctx.obj = load_cfg(config_path, {"model": model})
    ctx.obj["replay"] = replay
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
@click.option("--limit", type=int, default=None, help="only the first N incidents")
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
    click.echo(f"run {stage}: {json.dumps(stages.run_profiles(cfg, provider, vocab, limit, log=click.echo), sort_keys=True)}")


if __name__ == "__main__":
    main()
