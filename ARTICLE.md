# Build an AI Agent That Makes Every Competitive Insight Traceable With Similarweb MCP and Python

Competitive-intelligence agents become useful only when every conclusion can be traced back to the data that produced it. Connecting a language model to a traffic analytics service does not establish that its conclusions are correct. A credible implementation also requires controlled tool discovery, consistent reporting periods, deterministic calculations, preserved responses, and evidence references that survive into the final brief. Similarweb's Model Context Protocol (MCP) integration provides the connection to competitive data, while Python enforces the analytical rules. The example addresses a narrow question: which of three competing websites gained traffic between two complete months, and what warrants further investigation? In the successful sample run, Asana records a 7.95% increase, supported by a saved request and response. These figures are synthetic teaching data, not Similarweb measurements or actual traffic figures for any named company.

## Separating Tool Access From Analysis

[MCP standardizes communication](https://dzone.com/articles/model-context-protocol-mcp-guide-architecture-uses-implementation) between applications and external tools, but it does not provide the competitive-analysis workflow itself. The Python application manages configuration, retrieval limits, persistence, validation, calculations, and reporting. An MCP client discovers and invokes permitted Similarweb tools. Similarweb provides the source estimates in live mode. An optional language model selects an investigation action from validated evidence; it does not calculate or invent figures. Separating these responsibilities makes the example reproducible even when credentials are unavailable.

## Running the Reproducible Example

The [companion project](https://github.com/Akhilmadineni/similarweb-mcp-traceable-agent) includes the complete Python implementation in [`agent.py`](https://github.com/Akhilmadineni/similarweb-mcp-traceable-agent/blob/main/agent.py), a README, configuration with credential placeholders, fixture responses, tests, and both generated reports. The local fixture client substitutes for the remote service and uses a clearly labeled fixture-only tool name. It is a test double rather than a local MCP server. Both offline runs use the Python standard library, so Python 3.11 or later and an empty virtual environment are sufficient. The source can be cloned or downloaded as a ZIP; the following commands clone the repository before running the example.

```bash
git clone https://github.com/Akhilmadineni/similarweb-mcp-traceable-agent.git
cd similarweb-mcp-traceable-agent
python3 -m venv .venv
source .venv/bin/activate
python agent.py fixture --scenario success --out outputs/success
python agent.py fixture --scenario missing --out outputs/missing
python -m unittest discover -s tests -v
```

The example configuration fixes the three domains, metric, country, device scope, and reporting months. September and October 2026 are consecutive complete calendar months selected for a stable demonstration, not asserted to be the latest periods published by Similarweb. A live run must confirm the latest two complete periods available for the same scope before changing the configuration. Selecting the same geography and device category for every request prevents changes in coverage from appearing as changes in traffic. Estimated monthly visits are the only required metric; additional marketing-channel data is intentionally excluded from the initial comparison.

```json
{
  "domains": ["asana.com", "monday.com", "clickup.com"],
  "months": ["2026-09", "2026-10"],
  "country": "us",
  "device": "desktop",
  "metric": "estimated_visits",
  "max_tool_calls": 3
}
```

## Discovering the Live Contract

The live adapter begins with discovery instead of guessing tool names. The [Similarweb MCP documentation](https://developers.similarweb.com/docs/similarweb-mcp) identifies traffic and engagement as an available capability and includes visits among its metrics. Its documented endpoint is `https://mcp.similarweb.com`. The [custom connector example](https://developers.similarweb.com/docs/cursor-mcp-integration) supplies an `api-key` header, and access requires an appropriately entitled account. The bundled implementation uses the [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk) with Streamable HTTP. Endpoint compatibility with that transport remains part of live verification. The dependency file pins the selected SDK and its supporting libraries; installation and authenticated calls have not been exercised in the offline environment.

```bash
python -m pip install -r requirements-live.txt
cp config.example.json config.local.json
export SIMILARWEB_API_KEY='<credential>'
python agent.py discover --config config.local.json --out outputs/discovery
```

The discovery command writes the returned tool catalog to `tools.json`. The available name and input schema become the contract for live retrieval. An operator must confirm the exact argument mapping, response mapping, returned metadata, and available months before enabling live execution. This explicit gate avoids assuming that a public capability label is a stable protocol identifier. The adapter uses JSON Schema to check arguments and JSON Pointers to extract provider-returned fields. An incompatible response stops the run rather than being normalized into plausible-looking values. Credentials remain in environment variables rather than configuration files or saved request envelopes.

## Preserving Evidence and Validating Comparisons

The retrieval loop permits one call per configured domain. Each call requests both months, and the result is persisted before normalization. The following excerpt illustrates the core evidence-persistence boundary from the implementation.

```python
raw = await client.call_tool(name, args)
write_json(out / evidence_file, {
    "source": "synthetic" if mode == "fixture" else "live_mcp",
    "retrieved_at": datetime.now(timezone.utc).isoformat(),
    "tool": name,
    "arguments": args,
    "requested_scope": requested,
    "response": raw
})
```

For Asana, the saved fixture request identifies `fixture_monthly_visits`, `asana.com`, the two reporting months, US geography, desktop scope, and the visits metric. The corresponding `evidence-01.json` file contains that request, its retrieval timestamp, and the complete fixture response. The saved request arguments are shown here.

```json
{
  "domain": "asana.com",
  "months": ["2026-09", "2026-10"],
  "country": "us", "device": "desktop",
  "metric": "estimated_visits",
  "granularity": "monthly", "unit": "visits"
}
```

Its response includes the following two monthly records; the actual evidence envelope also preserves domain and scope metadata.

```json
{
  "rows": [
  {"month": "2026-09", "value": 8800000},
  {"month": "2026-10", "value": 9500000}
  ]
}
```

Retrieval time and reporting time represent different concepts. A response retrieved after October does not become a measurement of the retrieval month. During normalization, the application checks the domain, geography, device, metric, unit, and granularity, then rejects unexpected or duplicated reporting months. A missing month or null estimate remains absent. A reported zero remains a legitimate value and is never confused with missing data. The normalized records retain the evidence filename, allowing later claims to be reconstructed without repeating a potentially expensive external request.

Arithmetic happens only after validation. The comparison function returns an incomplete status before subtraction whenever either period lacks a value. Otherwise, it calculates absolute change and rounds the percentage for display. A zero baseline makes percentage growth undefined even when absolute change can be calculated. The ranking uses the underlying ratio rather than the rounded displayed percentage, preventing rounding from changing the order of nearly identical results.

```python
if old is None or new is None:
    return out

delta = new - old
out.update(absolute_change=delta,
           status="zero_baseline" if old == 0 else "complete")
if old:
    out["percentage_change"] = str(
        (Decimal(delta) * 100 / Decimal(old)).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP))
```

## Comparing Complete and Missing-Data Runs

The successful run produces `normalized.json`, `comparisons.json`, three evidence files, and `brief.md`. The generated brief records the comparison scope and explicitly identifies the data as synthetic. The central observations are reproduced below from the local run.

```text
asana.com: 8,800,000 → 9,500,000 visits. Absolute change +700,000;
percentage change +7.95%. Evidence: evidence-01.json.

monday.com: 8,300,000 → 8,600,000 visits. Absolute change +300,000;
percentage change +3.61%. Evidence: evidence-02.json.

clickup.com: 5,800,000 → 5,480,000 visits. Absolute change -320,000;
percentage change -5.52%. Evidence: evidence-03.json.
```

Asana has the largest positive percentage movement in this fictional comparison, followed by Monday.com, while ClickUp declines. The suggested next investigation is traffic-channel mix. The brief does not attribute movement to a campaign, search ranking, or product launch because the collected evidence does not establish any of those explanations. Monthly totals are also not adjusted for differences in the number of calendar days. That qualification matters when interpreting September-to-October comparisons. Traffic estimates alone cannot establish revenue impact or market share.

The missing-data run changes only the October ClickUp value to JSON `null`. The same retrieval and validation code executes again, preserving the original September observation and the missing October value. The generated brief contains the following replacement finding.

```text
clickup.com: 5,800,000 → missing visits. Comparison incomplete;
no change calculated and excluded from ranking. Evidence: evidence-03.json.
```

Asana and Monday.com retain their original values and positions, while ClickUp is removed from the percentage ranking. The next investigation changes to confirming coverage and availability. No zero is substituted, and no false decline is calculated. This distinguishes an incomplete analytical result from a failed transport or authentication request: the former may still support partial findings, whereas the latter requires resolving the integration error. The CLI terminates on live tool errors rather than fabricating replacement values.

An optional model-assisted run adds `--llm` after configuring `OPENAI_API_KEY` and `OPENAI_MODEL`. The model sees normalized comparisons and chooses an approved investigation action. It cannot supply report numbers, and unsupported action identifiers are rejected. The deterministic renderer remains responsible for every numerical statement and its source reference. Both demonstrated fixture runs use the deterministic mode, not a live model. Eight automated tests passed in the offline validation, covering comparison arithmetic, real zero values, zero baselines, missing observations, incompatible scope, duplicate periods, configuration, and report/evidence consistency.

Before publishing live results, Similarweb access still needs to establish exact tool schemas, transport compatibility, response metadata, monthly availability, coverage limitations, entitlement, and credit behavior. The [setup documentation](https://docs.similarweb.com/api-v5/mcp-integration/mcp-setup) describes account requirements and credit consumption. The companion project isolates these outstanding checks in `LIVE_VALIDATION.md` and keeps live data out of version control by default.

A reliable competitive-intelligence agent is not defined by how fluently a model summarizes traffic. Reliability depends on the ability to reconstruct every finding from a compatible set of observations, understand what remains missing, and distinguish measured movement from possible explanations. Similarweb MCP provides standardized access to external intelligence, while Python supplies the controls that make the resulting brief reproducible and auditable. The same evidence-first design can support scheduled comparisons and historical alerts after the live contract is validated, without weakening the rules that make every competitive insight traceable.
