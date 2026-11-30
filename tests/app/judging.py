"""A test's reviewer for the worked cases (docs/progress/M50): answers what the check answers, so approval can go on."""


def judge(c, pid, clause, reviewer="t"):
    got = c.get(f"/api/projects/{pid}/cases", params={"clause": clause}).json()
    if not got.get("available"):
        return got
    send = lambda answers: c.post(f"/api/projects/{pid}/cases",  # noqa: E731
                                  json={"clause": clause, "answers": answers, "reviewer": reviewer})
    first = send({case["id"]: "unsure" for case in got["cases"]}).json()
    return send({r["id"]: r["check"] for r in first["results"]}).json()
