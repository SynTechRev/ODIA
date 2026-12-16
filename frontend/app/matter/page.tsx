'use client';

/**
 * Matter View Page (v3.9.3) - file-level chain-of-custody explorer.
 *
 * Shows all documents belonging to a named matter_id: their provenance
 * (source_filename, portal_url, corpus_path, jurisdiction), every audit
 * pass, and all findings across passes.  Linked from Documents page or
 * reached directly by searching for a matter_id or filename.
 */

import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { DashboardLayout } from '@/components/dashboard/DashboardLayout';
import { Card } from '@/components/base/Card';
import { Button } from '@/components/base/Button';
import { HeroMetricTile } from '@/components/hero/HeroMetricTile';
import { PullToRefresh } from '@/components/mobile/PullToRefresh';
import { getAPIClient } from '@/lib/api/client';
import type {
  MatterDocument,
  MatterFinding,
  MatterPass,
  MatterSearchItem,
  MatterSearchResponse,
  MatterViewResponse,
} from '@/lib/api/client';

// ---------------------------------------------------------------------------
// Client-side delta computation (avoids an extra round-trip since we
// already have all findings loaded in the matter view response).
// ---------------------------------------------------------------------------

interface DeltaResult {
  passA: number;
  passB: number;
  scalarDelta: number | null;
  findingCountDelta: number;
  added: MatterFinding[];
  removed: MatterFinding[];
  changed: { anomaly_id: string; issue: string; from: string; to: string }[];
  severityDelta: { critical: number; high: number; medium: number; low: number };
}

function computePassDelta(passA: MatterPass, passB: MatterPass): DeltaResult {
  const idsA = new Set(passA.findings.map((f) => f.anomaly_id).filter(Boolean));
  const idsB = new Set(passB.findings.map((f) => f.anomaly_id).filter(Boolean));

  const added = passB.findings.filter((f) => f.anomaly_id && !idsA.has(f.anomaly_id));
  const removed = passA.findings.filter((f) => f.anomaly_id && !idsB.has(f.anomaly_id));

  const mapA = new Map(passA.findings.map((f) => [f.anomaly_id, f]));
  const mapB = new Map(passB.findings.map((f) => [f.anomaly_id, f]));
  const changed: DeltaResult['changed'] = [];
  for (const id of idsA) {
    if (idsB.has(id)) {
      const fA = mapA.get(id)!;
      const fB = mapB.get(id)!;
      if (fA.severity !== fB.severity) {
        changed.push({ anomaly_id: id, issue: fB.issue, from: fA.severity, to: fB.severity });
      }
    }
  }

  const sevKeys = ['critical', 'high', 'medium', 'low'] as const;
  const severityDelta = {} as DeltaResult['severityDelta'];
  for (const k of sevKeys) {
    severityDelta[k] = (passB.by_severity[k] ?? 0) - (passA.by_severity[k] ?? 0);
  }

  const scalarDelta =
    passA.scalar_score != null && passB.scalar_score != null
      ? Math.round((passB.scalar_score - passA.scalar_score) * 1e6) / 1e6
      : null;

  return {
    passA: passA.audit_pass,
    passB: passB.audit_pass,
    scalarDelta,
    findingCountDelta: passB.anomaly_count - passA.anomaly_count,
    added,
    removed,
    changed,
    severityDelta,
  };
}

// ---------------------------------------------------------------------------
// Constants / helpers
// ---------------------------------------------------------------------------

type Severity = 'critical' | 'high' | 'medium' | 'low';

const SEV_BADGE: Record<Severity, string> = {
  critical: 'hud-sev hud-sev-critical',
  high: 'hud-sev hud-sev-high',
  medium: 'hud-sev hud-sev-medium',
  low: 'hud-sev hud-sev-low',
};

function sevBadge(sev: string): string {
  return SEV_BADGE[sev as Severity] ?? 'hud-sev hud-sev-low';
}

function fmtDate(ts: string | null): string {
  if (!ts) return 'N/A';
  try {
    return new Date(ts).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
    });
  } catch {
    return ts;
  }
}

function fmtScore(n: number | null): string {
  if (n == null) return 'N/A';
  return n.toFixed(3);
}

// ---------------------------------------------------------------------------
// Sub-components
// ---------------------------------------------------------------------------

function SeverityBar({
  by_severity,
}: {
  by_severity: { critical: number; high: number; medium: number; low: number };
}) {
  const { critical, high, medium, low } = by_severity;
  return (
    <div className="flex flex-wrap gap-2 mt-1">
      {critical > 0 && (
        <span className={sevBadge('critical')}>
          {critical} critical
        </span>
      )}
      {high > 0 && (
        <span className={sevBadge('high')}>
          {high} high
        </span>
      )}
      {medium > 0 && (
        <span className={sevBadge('medium')}>
          {medium} medium
        </span>
      )}
      {low > 0 && (
        <span className={sevBadge('low')}>
          {low} low
        </span>
      )}
      {critical === 0 && high === 0 && medium === 0 && low === 0 && (
        <span className="text-xs text-gray-400">no findings</span>
      )}
    </div>
  );
}

function FindingsTable({ findings }: { findings: MatterFinding[] }) {
  const [filterSev, setFilterSev] = useState<string>('all');
  const [filterLayer, setFilterLayer] = useState<string>('');

  const layers = useMemo(
    () => Array.from(new Set(findings.map((f) => f.layer))).sort(),
    [findings],
  );

  const visible = useMemo(
    () =>
      findings.filter(
        (f) =>
          (filterSev === 'all' || f.severity === filterSev) &&
          (filterLayer === '' || f.layer === filterLayer),
      ),
    [findings, filterSev, filterLayer],
  );

  if (findings.length === 0) {
    return (
      <p className="text-xs text-gray-400 py-2">No findings for this pass.</p>
    );
  }

  return (
    <div>
      {/* Filter bar */}
      <div className="flex flex-wrap gap-2 mb-3">
        <select
          value={filterSev}
          onChange={(e) => setFilterSev(e.target.value)}
          className="hud-input text-xs px-2 py-1"
        >
          <option value="all">All severities</option>
          <option value="critical">critical</option>
          <option value="high">high</option>
          <option value="medium">medium</option>
          <option value="low">low</option>
        </select>
        <select
          value={filterLayer}
          onChange={(e) => setFilterLayer(e.target.value)}
          className="hud-input text-xs px-2 py-1"
        >
          <option value="">All layers</option>
          {layers.map((l) => (
            <option key={l} value={l}>
              {l}
            </option>
          ))}
        </select>
        {(filterSev !== 'all' || filterLayer !== '') && (
          <button
            type="button"
            onClick={() => {
              setFilterSev('all');
              setFilterLayer('');
            }}
            className="text-xs text-gray-500 hover:text-gray-300 underline"
          >
            clear
          </button>
        )}
        <span className="text-xs text-gray-400 ml-auto self-center">
          {visible.length} / {findings.length}
        </span>
      </div>

      {/* Table */}
      <div className="overflow-x-auto">
        <table className="w-full text-xs">
          <thead>
            <tr className="text-left text-gray-400 border-b border-gray-200 dark:border-gray-700">
              <th className="pb-2 pr-3 font-medium uppercase tracking-wider">Sev</th>
              <th className="pb-2 pr-3 font-medium uppercase tracking-wider">Layer</th>
              <th className="pb-2 font-medium uppercase tracking-wider">Issue</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-100 dark:divide-gray-800">
            {visible.map((f) => (
              <tr key={f.id} className="align-top">
                <td className="pt-2 pb-2 pr-3 whitespace-nowrap">
                  <span className={sevBadge(f.severity)}>{f.severity}</span>
                </td>
                <td className="pt-2 pb-2 pr-3 whitespace-nowrap text-gray-500">
                  {f.layer}
                </td>
                <td className="pt-2 pb-2 text-gray-700 dark:text-gray-300">
                  {f.issue}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {visible.length === 0 && (
          <p className="text-xs text-gray-400 text-center py-3">
            No findings match the current filter.
          </p>
        )}
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// DeltaPanel - shows diff between two adjacent passes
// ---------------------------------------------------------------------------

function DeltaArrow({ delta }: { delta: number }) {
  if (delta === 0) return <span className="text-gray-400">0</span>;
  const cls = delta > 0 ? 'text-red-500' : 'text-emerald-500';
  const sign = delta > 0 ? '+' : '';
  return <span className={cls}>{sign}{delta}</span>;
}

function DeltaPanel({ passA, passB }: { passA: MatterPass; passB: MatterPass }) {
  const [expanded, setExpanded] = useState(false);
  const delta = useMemo(() => computePassDelta(passA, passB), [passA, passB]);
  const hasChanges =
    delta.added.length > 0 || delta.removed.length > 0 || delta.changed.length > 0;

  return (
    <div className="border-l-2 border-dashed border-gray-200 dark:border-gray-700 ml-4 pl-4 py-1">
      <div
        className="flex items-center gap-3 cursor-pointer select-none"
        onClick={() => setExpanded((x) => !x)}
        role="button"
        tabIndex={0}
        onKeyDown={(e) => e.key === 'Enter' && setExpanded((x) => !x)}
      >
        <span className="text-xs text-gray-400 uppercase tracking-wider">
          delta pass {delta.passA} to {delta.passB}
        </span>
        <span className="text-xs">
          findings: <DeltaArrow delta={delta.findingCountDelta} />
        </span>
        {delta.scalarDelta != null && (
          <span className="text-xs">
            score:{' '}
            <span className={delta.scalarDelta > 0 ? 'text-emerald-500' : delta.scalarDelta < 0 ? 'text-red-500' : 'text-gray-400'}>
              {delta.scalarDelta > 0 ? '+' : ''}{delta.scalarDelta.toFixed(3)}
            </span>
          </span>
        )}
        {hasChanges && (
          <span className="text-xs text-gray-400">{expanded ? 'collapse' : 'expand'}</span>
        )}
        {!hasChanges && (
          <span className="text-xs text-gray-300 italic">no finding changes</span>
        )}
      </div>

      {expanded && hasChanges && (
        <div className="mt-3 space-y-3">
          {delta.added.length > 0 && (
            <div>
              <p className="text-xs font-semibold text-emerald-600 uppercase tracking-wider mb-1">
                Added ({delta.added.length})
              </p>
              <div className="space-y-1">
                {delta.added.map((f) => (
                  <div key={f.id} className="flex items-start gap-2 text-xs">
                    <span className={sevBadge(f.severity)}>{f.severity}</span>
                    <span className="text-gray-600 dark:text-gray-400">{f.layer}</span>
                    <span className="text-gray-700 dark:text-gray-300">{f.issue}</span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {delta.removed.length > 0 && (
            <div>
              <p className="text-xs font-semibold text-red-500 uppercase tracking-wider mb-1">
                Removed ({delta.removed.length})
              </p>
              <div className="space-y-1">
                {delta.removed.map((f) => (
                  <div key={f.id} className="flex items-start gap-2 text-xs line-through opacity-60">
                    <span className={sevBadge(f.severity)}>{f.severity}</span>
                    <span className="text-gray-600 dark:text-gray-400">{f.layer}</span>
                    <span className="text-gray-700 dark:text-gray-300">{f.issue}</span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {delta.changed.length > 0 && (
            <div>
              <p className="text-xs font-semibold text-amber-500 uppercase tracking-wider mb-1">
                Severity changed ({delta.changed.length})
              </p>
              <div className="space-y-1">
                {delta.changed.map((c) => (
                  <div key={c.anomaly_id} className="flex items-start gap-2 text-xs">
                    <span className={sevBadge(c.from)}>{c.from}</span>
                    <span className="text-gray-400">to</span>
                    <span className={sevBadge(c.to)}>{c.to}</span>
                    <span className="text-gray-700 dark:text-gray-300">{c.issue}</span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

function PassCard({ pass }: { pass: MatterPass }) {
  const [expanded, setExpanded] = useState(false);
  return (
    <div className="hud-panel p-4">
      <div
        className="flex items-center justify-between cursor-pointer"
        onClick={() => setExpanded((x) => !x)}
        role="button"
        tabIndex={0}
        onKeyDown={(e) => e.key === 'Enter' && setExpanded((x) => !x)}
      >
        <div>
          <span className="text-xs font-semibold text-gray-500 uppercase tracking-wider mr-2">
            Pass {pass.audit_pass}
          </span>
          <span className="text-xs text-gray-400">
            {fmtDate(pass.analysis_timestamp)}
            {pass.engine_version && (
              <span className="ml-2 opacity-60">v{pass.engine_version}</span>
            )}
          </span>
          <SeverityBar by_severity={pass.by_severity} />
        </div>
        <div className="text-right flex flex-col items-end gap-1">
          <span className="text-xs text-gray-400">
            scalar: {fmtScore(pass.scalar_score)}
          </span>
          <span className="text-xs text-gray-500">
            {pass.anomaly_count} finding{pass.anomaly_count !== 1 ? 's' : ''}
          </span>
          <span className="text-xs text-gray-400">{expanded ? 'hide' : 'show'} findings</span>
        </div>
      </div>
      {pass.summary && (
        <p className="text-xs text-gray-500 mt-2 italic">{pass.summary}</p>
      )}
      {expanded && (
        <div className="mt-4 border-t border-gray-100 dark:border-gray-700 pt-4">
          <FindingsTable findings={pass.findings} />
        </div>
      )}
    </div>
  );
}

function DocumentCard({ doc }: { doc: MatterDocument }) {
  const [expanded, setExpanded] = useState(true);
  return (
    <Card variant="bordered">
      <div className="p-4">
        {/* Document header */}
        <div
          className="flex items-start justify-between cursor-pointer"
          onClick={() => setExpanded((x) => !x)}
          role="button"
          tabIndex={0}
          onKeyDown={(e) => e.key === 'Enter' && setExpanded((x) => !x)}
        >
          <div className="min-w-0 flex-1">
            <h3 className="font-semibold text-gray-900 dark:text-gray-100 text-sm">
              {doc.title}
            </h3>
            <div className="flex flex-wrap gap-x-4 gap-y-1 mt-1">
              {doc.source_filename && (
                <span className="text-xs text-gray-400">
                  file: {doc.source_filename}
                </span>
              )}
              {doc.jurisdiction && (
                <span className="text-xs text-gray-400">
                  jurisdiction: {doc.jurisdiction}
                </span>
              )}
              <span className="text-xs text-gray-400">
                type: {doc.document_type}
              </span>
              {doc.created_at && (
                <span className="text-xs text-gray-400">
                  ingested: {fmtDate(doc.created_at)}
                </span>
              )}
            </div>
            {doc.portal_url && (
              <a
                href={doc.portal_url}
                target="_blank"
                rel="noopener noreferrer"
                className="text-xs text-blue-500 hover:underline mt-1 inline-block"
                onClick={(e) => e.stopPropagation()}
              >
                portal link
              </a>
            )}
          </div>
          <span className="text-xs text-gray-400 ml-4 shrink-0 mt-1">
            {doc.passes.length} pass{doc.passes.length !== 1 ? 'es' : ''}
            {expanded ? ' (collapse)' : ' (expand)'}
          </span>
        </div>

        {/* Passes */}
        {expanded && (
          <div className="mt-4 space-y-3">
            {doc.passes.length === 0 ? (
              <p className="text-xs text-gray-400">No audit passes recorded.</p>
            ) : (
              doc.passes.map((p, idx) => (
                <React.Fragment key={`${p.analysis_id}-${p.audit_pass}`}>
                  {idx > 0 && (
                    <DeltaPanel passA={doc.passes[idx - 1]} passB={p} />
                  )}
                  <PassCard pass={p} />
                </React.Fragment>
              ))
            )}
          </div>
        )}
      </div>
    </Card>
  );
}

// ---------------------------------------------------------------------------
// Search results list
// ---------------------------------------------------------------------------

function SearchResultsList({
  items,
  onSelect,
}: {
  items: MatterSearchItem[];
  onSelect: (item: MatterSearchItem) => void;
}) {
  if (items.length === 0) {
    return (
      <Card variant="bordered">
        <div className="text-center py-6">
          <p className="text-gray-500 text-sm">No matching matters found.</p>
        </div>
      </Card>
    );
  }
  return (
    <div className="space-y-2">
      {items.map((item) => (
        <button
          key={item.document_id}
          type="button"
          onClick={() => onSelect(item)}
          className="w-full text-left hud-panel hud-panel-dense p-4 transition-colors hover:bg-gray-50 dark:hover:bg-gray-800"
        >
          <div className="flex items-center justify-between gap-4">
            <div className="min-w-0 flex-1">
              <p className="font-medium text-gray-900 dark:text-gray-100 text-sm truncate">
                {item.title}
              </p>
              <div className="flex flex-wrap gap-x-3 mt-0.5">
                {item.matter_id && (
                  <span className="text-xs text-gray-400 truncate max-w-xs">
                    {item.matter_id}
                  </span>
                )}
                {item.source_filename && (
                  <span className="text-xs text-gray-500 truncate max-w-xs">
                    {item.source_filename}
                  </span>
                )}
              </div>
            </div>
            <div className="text-right shrink-0">
              {item.jurisdiction && (
                <span className="text-xs text-gray-400">{item.jurisdiction}</span>
              )}
            </div>
          </div>
        </button>
      ))}
    </div>
  );
}

// ---------------------------------------------------------------------------
// Main page
// ---------------------------------------------------------------------------

export default function MatterPage() {
  const client = useMemo(() => getAPIClient(), []);

  const [query, setQuery] = useState('');
  const [debouncedQuery, setDebouncedQuery] = useState('');
  const debounceRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  const [searchResults, setSearchResults] = useState<MatterSearchResponse | null>(null);
  const [searchLoading, setSearchLoading] = useState(false);
  const [searchError, setSearchError] = useState<string | null>(null);

  const [selectedMatterId, setSelectedMatterId] = useState<string | null>(null);
  const [matterData, setMatterData] = useState<MatterViewResponse | null>(null);
  const [matterLoading, setMatterLoading] = useState(false);
  const [matterError, setMatterError] = useState<string | null>(null);

  const handleRefresh = useCallback(() => {
    if (selectedMatterId) {
      setMatterData(null);
      setMatterError(null);
      setMatterLoading(true);
      client
        .getMatter(selectedMatterId)
        .then((r) => {
          setMatterData(r);
          setMatterLoading(false);
        })
        .catch((e) => {
          setMatterError(e?.message || 'Failed to load matter');
          setMatterLoading(false);
        });
    }
  }, [client, selectedMatterId]);

  // Debounce the query input before firing search.
  const handleQueryChange = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      const val = e.target.value;
      setQuery(val);
      if (debounceRef.current) clearTimeout(debounceRef.current);
      debounceRef.current = setTimeout(() => setDebouncedQuery(val), 350);
    },
    [],
  );

  // Run search whenever debouncedQuery changes.
  useEffect(() => {
    if (!debouncedQuery.trim()) {
      setSearchResults(null);
      setSearchError(null);
      return;
    }
    let cancelled = false;
    setSearchLoading(true);
    setSearchError(null);
    client
      .searchMatters(debouncedQuery.trim())
      .then((r) => {
        if (!cancelled) {
          setSearchResults(r);
          setSearchLoading(false);
        }
      })
      .catch((e) => {
        if (!cancelled) {
          setSearchError(e?.message || 'Search failed');
          setSearchLoading(false);
        }
      });
    return () => {
      cancelled = true;
    };
  }, [client, debouncedQuery]);

  // Load full matter when selectedMatterId changes.
  useEffect(() => {
    if (!selectedMatterId) return;
    let cancelled = false;
    setMatterLoading(true);
    setMatterError(null);
    setMatterData(null);
    client
      .getMatter(selectedMatterId)
      .then((r) => {
        if (!cancelled) {
          setMatterData(r);
          setMatterLoading(false);
        }
      })
      .catch((e) => {
        if (!cancelled) {
          setMatterError(e?.message || 'Failed to load matter');
          setMatterLoading(false);
        }
      });
    return () => {
      cancelled = true;
    };
  }, [client, selectedMatterId]);

  const handleSelectItem = useCallback((item: MatterSearchItem) => {
    setSelectedMatterId(item.matter_id ?? item.document_id);
    setQuery(item.matter_id ?? item.title);
    setSearchResults(null);
  }, []);

  const handleBack = useCallback(() => {
    setSelectedMatterId(null);
    setMatterData(null);
    setMatterError(null);
    setQuery('');
    setDebouncedQuery('');
    setSearchResults(null);
  }, []);

  return (
    <DashboardLayout>
      <PullToRefresh onRefresh={handleRefresh}>
        <div className="space-y-4">
          {/* Hero */}
          <section className="page-hero-documents hud-brackets p-6 md:p-8 relative overflow-hidden">
            <div className="relative z-10">
              <div className="hud-label-accent hud-amber mb-3">
                [ MATTER VIEW · CHAIN-OF-CUSTODY ]
              </div>
              <h1 className="hud-heading text-2xl md:text-3xl">Matter View</h1>
              <p className="hud-subtext mt-3 max-w-3xl">
                Search by matter ID, filename, or document title to view the
                complete chain-of-custody: provenance, audit passes, and all
                findings across passes for a named matter.
              </p>

              {matterData && (
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mt-6 max-w-2xl">
                  <HeroMetricTile
                    label="Documents"
                    value={matterData.documents.length}
                    tone="gold"
                  />
                  <HeroMetricTile
                    label="Passes"
                    value={matterData.total_passes}
                    tone="emerald"
                  />
                  <HeroMetricTile
                    label="Findings"
                    value={matterData.total_findings}
                    tone="signal"
                  />
                  <HeroMetricTile
                    label="Critical"
                    value={matterData.by_severity.critical}
                    tone="signal"
                  />
                </div>
              )}
            </div>
          </section>

          {/* Search input */}
          {!selectedMatterId && (
            <Card variant="bordered">
              <div className="p-4">
                <label className="block text-xs uppercase tracking-wider text-gray-400 mb-2">
                  Search matter ID, filename, or title
                </label>
                <input
                  type="text"
                  value={query}
                  onChange={handleQueryChange}
                  placeholder="e.g. 2024-02831, budget_amendment.pdf, Resolution No. 2024-15"
                  className="hud-input w-full px-3 py-2 text-sm"
                  autoFocus
                />
                {searchLoading && (
                  <p className="text-xs text-gray-400 mt-2">Searching…</p>
                )}
                {searchError && (
                  <p className="text-xs text-red-500 mt-2">{searchError}</p>
                )}
              </div>
            </Card>
          )}

          {/* Back button when matter is loaded */}
          {selectedMatterId && (
            <div className="flex items-center gap-3">
              <Button variant="secondary" onClick={handleBack}>
                Back to Search
              </Button>
              {matterData && (
                <span className="text-sm text-gray-500 truncate">
                  {matterData.matter_id}
                </span>
              )}
            </div>
          )}

          {/* Search results */}
          {!selectedMatterId && searchResults && !searchLoading && (
            <div>
              <p className="text-xs text-gray-400 mb-2">
                {searchResults.total} result{searchResults.total !== 1 ? 's' : ''} for &ldquo;
                {searchResults.query}&rdquo;
              </p>
              <SearchResultsList
                items={searchResults.items}
                onSelect={handleSelectItem}
              />
            </div>
          )}

          {/* Matter loading state */}
          {matterLoading && (
            <Card variant="bordered">
              <div className="text-center py-12">
                <p className="text-gray-600">Loading matter…</p>
              </div>
            </Card>
          )}

          {/* Matter error */}
          {matterError && (
            <Card variant="bordered">
              <div className="text-center py-12">
                <h3 className="text-xl font-semibold text-gray-900 mb-2">
                  Failed to load matter
                </h3>
                <p className="text-gray-600 mb-6">{matterError}</p>
                <Button variant="primary" onClick={handleRefresh}>
                  Retry
                </Button>
              </div>
            </Card>
          )}

          {/* Matter view */}
          {matterData && !matterLoading && (
            <div className="space-y-4">
              {/* Aggregate severity strip */}
              <div className="flex items-center gap-2 px-1">
                <span className="text-xs text-gray-400 uppercase tracking-wider mr-2">
                  All passes
                </span>
                <SeverityBar by_severity={matterData.by_severity} />
              </div>

              {/* Document cards */}
              {matterData.documents.map((doc) => (
                <DocumentCard key={doc.document_id} doc={doc} />
              ))}

              {matterData.documents.length === 0 && (
                <Card variant="bordered">
                  <div className="text-center py-8">
                    <p className="text-gray-500">
                      No documents found for matter &ldquo;{matterData.matter_id}&rdquo;.
                    </p>
                  </div>
                </Card>
              )}
            </div>
          )}

          {/* Empty / prompt state */}
          {!selectedMatterId && !searchResults && !searchLoading && (
            <Card variant="bordered">
              <div className="text-center py-12">
                <p className="text-gray-500 text-sm">
                  Enter a matter ID, filename, or document title above to begin.
                </p>
              </div>
            </Card>
          )}
        </div>
      </PullToRefresh>
    </DashboardLayout>
  );
}
