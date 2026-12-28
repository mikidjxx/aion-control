def rank(records):
    return sorted((r for r in records if r.get("technical_pass") is True),key=lambda r:(-float(r.get("artistic_score",0)),float(r.get("render_seconds",1e9))))
