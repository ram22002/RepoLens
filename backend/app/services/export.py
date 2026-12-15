import csv
import io

from app.schemas import FullRepoAnalytics


def export_analytics_csv(analytics: FullRepoAnalytics) -> bytes:
    buf = io.StringIO()
    writer = csv.writer(buf)
    o = analytics.overview
    writer.writerow(["Section", "Metric", "Value"])
    writer.writerow(["Overview", "Repository", o.full_name])
    writer.writerow(["Overview", "Description", o.description or ""])
    writer.writerow(["Overview", "Primary Language", o.language or "N/A"])
    writer.writerow(["Overview", "Stars", o.stars])
    writer.writerow(["Overview", "Forks", o.forks])
    writer.writerow(["Overview", "Watchers", o.watchers])
    writer.writerow(["Overview", "Open Issues", o.open_issues_count])
    writer.writerow(["Overview", "License", o.license_name or "None"])
    writer.writerow(["Overview", "Last Pushed", o.pushed_at or ""])

    writer.writerow(["Health", "Total Score", f"{analytics.health.total_score}/100"])
    writer.writerow(["Health", "Grade", analytics.health.grade])
    for c in analytics.health.criteria:
        writer.writerow(["Health Criterion", c.name, f"{c.score}/{c.max_score} ({c.detail})"])

    writer.writerow(["Commits", "Last 4 Weeks", analytics.commits.commits_last_4_weeks])
    writer.writerow(["Commits", "Last 12 Weeks", analytics.commits.commits_last_12_weeks])
    writer.writerow(["Contributors", "Sampled Count", analytics.contributors.total_contributors_sampled])
    writer.writerow(["Contributors", "Bus Factor (50%)", analytics.contributors.bus_factor_50_percent])

    writer.writerow(["Issues", "Closed (Sampled)", analytics.issues.closed_sampled_count])
    writer.writerow(["Issues", "Median Close Hours", analytics.issues.median_close_hours or "N/A"])
    writer.writerow(["Pull Requests", "Merge Rate %", analytics.pull_requests.merge_rate_percent])
    writer.writerow(["Pull Requests", "Median Merge Hours", analytics.pull_requests.median_merge_hours or "N/A"])

    for lang in analytics.languages[:10]:
        writer.writerow(["Language", lang.name, f"{lang.percentage}% ({lang.bytes} bytes)"])

    for contrib in analytics.contributors.contributors[:10]:
        writer.writerow(["Top Contributor", contrib.login, f"{contrib.contributions} ({contrib.share_percent}%)"])

    for check in analytics.documentation.checks:
        writer.writerow(["Documentation Check", check.label, "PASS" if check.present else "MISSING"])

    return buf.getvalue().encode("utf-8")


def _pdf_escape(text: str) -> str:
    ascii_text = text.encode("latin-1", errors="replace").decode("latin-1")
    return ascii_text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _build_pdf_from_lines(lines: list[tuple[str, bool]]) -> bytes:
    """Minimal pure-Python PDF 1.4 writer supporting bold headings and wrapped lines."""
    lines_per_page = 48
    pages_lines = [lines[i : i + lines_per_page] for i in range(0, len(lines), lines_per_page)] or [[]]

    objects: list[bytes] = []

    def add_obj(data: bytes) -> int:
        objects.append(data)
        return len(objects)

    # 1: Catalog, 2: Pages, 3: F1 Helvetica, 4: F2 Helvetica-Bold
    add_obj(b"<< /Type /Catalog /Pages 2 0 R >>")
    add_obj(b"")  # placeholder for Pages
    add_obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    add_obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>")

    page_obj_ids: list[int] = []
    for page_items in pages_lines:
        stream_cmds = ["BT"]
        y = 755
        for text, is_bold in page_items:
            font = "/F2" if is_bold else "/F1"
            size = 11 if is_bold else 9.5
            stream_cmds.append(f"{font} {size} Tf 48 {y} Td ({_pdf_escape(text)}) Tj -48 -{y} Td")
            y -= 15 if is_bold else 14
        stream_cmds.append("ET")
        stream_bytes = "\n".join(stream_cmds).encode("latin-1")
        content_id = add_obj(
            f"<< /Length {len(stream_bytes)} >>\nstream\n".encode("ascii") + stream_bytes + b"\nendstream"
        )
        page_id = add_obj(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            f"/Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents {content_id} 0 R >>".encode("ascii")
        )
        page_obj_ids.append(page_id)

    kids = " ".join(f"{pid} 0 R" for pid in page_obj_ids)
    objects[1] = f"<< /Type /Pages /Kids [{kids}] /Count {len(page_obj_ids)} >>".encode("ascii")

    out = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for idx, obj in enumerate(objects, start=1):
        offsets.append(len(out))
        out.extend(f"{idx} 0 obj\n".encode("ascii"))
        out.extend(obj)
        out.extend(b"\nendobj\n")

    xref_pos = len(out)
    out.extend(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    out.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        out.extend(f"{off:010d} 00000 n \n".encode("ascii"))
    out.extend(
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("ascii")
    )
    return bytes(out)


def export_analytics_pdf(analytics: FullRepoAnalytics) -> bytes:
    o = analytics.overview
    lines: list[tuple[str, bool]] = [
        (f"RepoLens Analytics Report: {o.full_name}", True),
        (f"URL: {o.html_url}", False),
        (f"Description: {(o.description or 'No description')[:95]}", False),
        ("", False),
        ("Repository Overview", True),
        (f"Stars: {o.stars:,}  |  Forks: {o.forks:,}  |  Open Issues: {o.open_issues_count:,}", False),
        (f"Primary Language: {o.language or 'N/A'}  |  License: {o.license_name or 'None'}", False),
        (f"Default Branch: {o.default_branch}  |  Last Pushed: {o.pushed_at or 'N/A'}", False),
        ("", False),
        (f"Health Score: {analytics.health.total_score}/100 (Grade {analytics.health.grade})", True),
    ]
    for c in analytics.health.criteria:
        lines.append((f"- {c.name}: {c.score}/{c.max_score} ({c.detail})", False))

    lines.append(("", False))
    lines.append(("Commits, Contributors & PRs", True))
    lines.append(
        (
            f"Commits (4w / 12w): {analytics.commits.commits_last_4_weeks} / {analytics.commits.commits_last_12_weeks}",
            False,
        )
    )
    lines.append(
        (
            f"Contributors sampled: {analytics.contributors.total_contributors_sampled} | "
            f"Bus Factor (50%): {analytics.contributors.bus_factor_50_percent}",
            False,
        )
    )
    lines.append(
        (
            f"PR Merge Rate: {analytics.pull_requests.merge_rate_percent}% | "
            f"Median Merge Time: {analytics.pull_requests.median_merge_hours or 'N/A'}h",
            False,
        )
    )
    lines.append(
        (
            f"Median Issue Close Time: {analytics.issues.median_close_hours or 'N/A'}h",
            False,
        )
    )

    lines.append(("", False))
    lines.append(("Top Languages", True))
    for lang in analytics.languages[:6]:
        lines.append((f"- {lang.name}: {lang.percentage}% ({lang.bytes:,} bytes)", False))

    lines.append(("", False))
    lines.append((f"Documentation & Governance ({analytics.documentation.score}/100)", True))
    for chk in analytics.documentation.checks:
        mark = "[PASS]" if chk.present else "[MISS]"
        lines.append((f"{mark} {chk.label}: {chk.details}", False))

    return _build_pdf_from_lines(lines)
