from utils.dbt import dbt
from utils.audit import tracked

if "transformer" not in globals():
    from mage_ai.data_preparation.decorators import transformer


@transformer
def build_dimensions(ctx, **kwargs):
    if ctx["skip"]:
        return ctx

    with tracked(ctx["job"], "build_dimensions"):
        dbt(ctx, "run --select +dim_zone tag:reference")
    return ctx
