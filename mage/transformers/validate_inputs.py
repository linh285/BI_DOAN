from utils.audit import tracked, assert_valid, event, transaction

if "transformer" not in globals():
    from mage_ai.data_preparation.decorators import transformer


@transformer
def validate_inputs(ctx, **kwargs):
    if ctx["skip"]:
        return ctx

    with tracked(ctx["job"], "validate_inputs"):
        job = ctx["job"]
        with transaction() as cursor:
            cursor.execute("select audit.validate_input(%s)", (job,))
            rejected = cursor.fetchone()[0]
            cursor.execute(
                """
                select count(*), count(*) filter(where q.file_id is null),
                       count(q.file_id), sum(round(t.total_amount::numeric,2))
                from staging.yellow_trip t left join audit.quarantine q
                on q.run_id=%s and q.file_id=t.file_id and q.row_ordinal=t.row_ordinal
            """,
                (job,),
            )
            rows, accepted, rejected_trips, net = cursor.fetchone()
            cursor.execute(
                "select expected_rows from audit.file_manifest where file_id=%s", (ctx["files"][0],)
            )
            expected = cursor.fetchone()[0]
            event(
                cursor,
                job,
                "validate_inputs",
                "quarantine",
                count=rejected,
                expected=expected,
                accepted_trips=accepted,
                rejected_trips=rejected_trips,
                net=net,
            )
        if expected != rows or accepted + rejected_trips != expected:
            raise ValueError("Trip coverage mismatch")
        assert_valid(job)
    return ctx
