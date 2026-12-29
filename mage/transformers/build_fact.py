from utils.dbt import dbt
from utils.audit import tracked

if "transformer" not in globals():
    from mage_ai.data_preparation.decorators import transformer


@transformer
def build_fact(ctx, **kwargs):
    if ctx["skip"]:
        return ctx

    with tracked(ctx["job"], "build_fact"):
        dbt(ctx, "run --select tag:trip")
    return ctx
