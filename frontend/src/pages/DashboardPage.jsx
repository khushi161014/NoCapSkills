import React, { useState } from "react";
import {
  ResponsiveContainer,
  RadarChart,
  PolarGrid,
  PolarAngleAxis,
  PolarRadiusAxis,
  Radar,
  Tooltip,
} from "recharts";
import { CheckCircle2, HelpCircle, XCircle, Compass, ArrowRight, Info } from "lucide-react";

const STATUS_BADGE = {
  matched: {
    label: "Direct Match",
    cls: "bg-emerald-50 text-emerald-700 border-emerald-200",
    Icon: CheckCircle2,
  },
  semantic_match: {
    label: "Semantic Credit",
    cls: "bg-amber-50 text-amber-700 border-amber-200",
    Icon: HelpCircle,
  },
  missing: {
    label: "Missing Gap",
    cls: "bg-rose-50 text-rose-700 border-rose-200",
    Icon: XCircle,
  },
};

const TIER_BADGE = {
  core: "bg-indigo-100 text-indigo-800",
  important: "bg-sky-100 text-sky-800",
  preferred: "bg-slate-100 text-slate-700",
};

export default function DashboardPage({ analysis, onSelectRole, onOpenRoadmap }) {
  const [filterStatus, setFilterStatus] = useState("all");

  if (!analysis) {
    return (
      <div className="bg-white border border-slate-200 rounded-2xl p-8 text-center text-sm text-slate-500">
        Complete Step 1 & 2 first to view your skill-gap dashboard.
      </div>
    );
  }

  const selected = analysis.selected_role_analysis;
  const filteredSkills = selected.skills_breakdown.filter((item) =>
    filterStatus === "all" ? true : item.status === filterStatus
  );

  const radarData = selected.category_breakdown.map((c) => ({
    category: c.category.replace(" & ", "\n& "),
    coverage: c.coverage_pct,
    fullMark: 100,
  }));

  return (
    <div className="space-y-6">
      {/* Header Banner */}
      <div className="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <div className="inline-flex items-center gap-1.5 text-xs font-semibold text-indigo-700 bg-indigo-50 px-2.5 py-1 rounded-full mb-2">
            <Compass className="w-3.5 h-3.5" />
            Explainable Career-Role Fit (No Black-Box Prediction)
          </div>
          <h2 className="text-xl font-bold text-slate-900">
            Skill-Gap Dashboard — {analysis.student_name}
          </h2>
          <p className="text-sm text-slate-600 mt-1">
            Comparing <span className="font-semibold">{analysis.confirmed_skill_count} confirmed skills</span> against structured industry role requirements.
          </p>
        </div>

        <button
          type="button"
          onClick={() => onOpenRoadmap(selected.role_id)}
          className="inline-flex items-center gap-2 px-5 py-3 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white text-sm font-semibold shadow-sm transition shrink-0"
        >
          View Learning Roadmap for {selected.role_title}
          <ArrowRight className="w-4 h-4" />
        </button>
      </div>

      {/* Role Recommendations Strip */}
      <div>
        <h3 className="text-sm font-bold text-slate-700 uppercase tracking-wide mb-3">
          Ranked Role Matches (Click any role to inspect gaps)
        </h3>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {analysis.recommended_roles.slice(0, 6).map((role, idx) => {
            const isSelected = role.role_id === selected.role_id;
            return (
              <button
                key={role.role_id}
                type="button"
                onClick={() => onSelectRole(role.role_id)}
                className={`text-left rounded-2xl p-4 border transition shadow-sm ${
                  isSelected
                    ? "bg-indigo-50/70 border-indigo-500 ring-2 ring-indigo-200"
                    : "bg-white border-slate-200 hover:border-indigo-300"
                }`}
              >
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <span className="text-xs font-semibold text-slate-500">
                      #{idx + 1} • {role.domain}
                    </span>
                    <div className="font-bold text-slate-900 text-base mt-0.5">{role.role_title}</div>
                  </div>
                  <div className="text-right">
                    <div className="text-lg font-extrabold text-indigo-600">{role.role_fit_pct}%</div>
                    <div className="text-[11px] text-slate-500">Role Fit</div>
                  </div>
                </div>

                {/* Transparent score decomposition */}
                <div className="mt-3 space-y-1.5 text-xs">
                  <div className="flex justify-between text-slate-600">
                    <span>Skill Readiness (80%)</span>
                    <span className="font-semibold text-slate-800">{role.skill_readiness_pct}%</span>
                  </div>
                  <div className="w-full bg-slate-200 h-1.5 rounded-full overflow-hidden">
                    <div
                      className="bg-emerald-500 h-full rounded-full"
                      style={{ width: `${role.skill_readiness_pct}%` }}
                    />
                  </div>
                  <div className="flex justify-between text-slate-600 pt-1">
                    <span>Preference Alignment (20%)</span>
                    <span className="font-semibold text-slate-800">{role.preference_alignment_pct}%</span>
                  </div>
                  <div className="w-full bg-slate-200 h-1.5 rounded-full overflow-hidden">
                    <div
                      className="bg-indigo-500 h-full rounded-full"
                      style={{ width: `${role.preference_alignment_pct}%` }}
                    />
                  </div>
                </div>

                <div className="mt-3 flex items-center gap-2 text-[11px] text-slate-600">
                  <span className="text-emerald-700 font-medium">{role.matched_count} matched</span>
                  <span>•</span>
                  <span className="text-amber-700 font-medium">{role.semantic_count} related</span>
                  <span>•</span>
                  <span className="text-rose-700 font-medium">{role.missing_count} missing</span>
                </div>
              </button>
            );
          })}
        </div>
      </div>

      {/* Deep-Dive Panel for Selected Role */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Category Radar */}
        <div className="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm flex flex-col">
          <h3 className="text-base font-bold text-slate-900">Category Coverage Radar</h3>
          <p className="text-xs text-slate-500 mt-1">{selected.role_title} ({selected.level})</p>

          <div className="h-64 w-full mt-4">
            <ResponsiveContainer width="100%" height="100%">
              <RadarChart data={radarData}>
                <PolarGrid stroke="#e2e8f0" />
                <PolarAngleAxis dataKey="category" tick={{ fill: "#475569", fontSize: 11 }} />
                <PolarRadiusAxis angle={30} domain={[0, 100]} tick={{ fontSize: 10 }} />
                <Radar
                  name="Coverage %"
                  dataKey="coverage"
                  stroke="#4f46e5"
                  fill="#6366f1"
                  fillOpacity={0.35}
                />
                <Tooltip formatter={(val) => `${val}%`} />
              </RadarChart>
            </ResponsiveContainer>
          </div>

          <div className="mt-4 bg-slate-50 border border-slate-200 rounded-xl p-3 text-xs text-slate-700 flex gap-2">
            <Info className="w-4 h-4 text-indigo-600 shrink-0 mt-0.5" />
            <div>{selected.explanation_summary}</div>
          </div>
        </div>

        {/* Detailed Skill Breakdown Table */}
        <div className="lg:col-span-2 bg-white border border-slate-200 rounded-2xl p-6 shadow-sm">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 mb-4">
            <div>
              <h3 className="text-base font-bold text-slate-900">
                Required vs. Current Skill Breakdown ({selected.role_title})
              </h3>
              <p className="text-xs text-slate-500 mt-0.5">{selected.summary}</p>
            </div>
            <div className="flex items-center gap-1.5 bg-slate-100 p-1 rounded-xl text-xs">
              {[
                { key: "all", label: "All" },
                { key: "missing", label: `Missing (${selected.missing_count})` },
                { key: "semantic_match", label: `Related (${selected.semantic_count})` },
                { key: "matched", label: `Matched (${selected.matched_count})` },
              ].map((tab) => (
                <button
                  key={tab.key}
                  type="button"
                  onClick={() => setFilterStatus(tab.key)}
                  className={`px-2.5 py-1 rounded-lg font-medium transition ${
                    filterStatus === tab.key
                      ? "bg-white text-slate-900 shadow-sm"
                      : "text-slate-600 hover:text-slate-900"
                  }`}
                >
                  {tab.label}
                </button>
              ))}
            </div>
          </div>

          <div className="divide-y divide-slate-100 max-h-[420px] overflow-y-auto pr-1">
            {filteredSkills.map((item) => {
              const badge = STATUS_BADGE[item.status];
              const Icon = badge.Icon;
              return (
                <div key={item.skill_id} className="py-3 flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-semibold text-sm text-slate-900">{item.skill_name}</span>
                      <span className={`text-[11px] font-semibold px-2 py-0.5 rounded-full uppercase ${TIER_BADGE[item.tier]}`}>
                        {item.tier}
                      </span>
                      <span className="text-[11px] text-slate-400">weight {item.weight}</span>
                    </div>
                    <p className="text-xs text-slate-600 mt-1">{item.explanation}</p>
                    {item.evidence && (
                      <p className="text-[11px] text-slate-400 mt-0.5">Evidence: {item.evidence}</p>
                    )}
                  </div>

                  <span
                    className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full border text-xs font-semibold shrink-0 self-start sm:self-center ${badge.cls}`}
                  >
                    <Icon className="w-3.5 h-3.5" />
                    {badge.label}
                  </span>
                </div>
              );
            })}
          </div>
        </div>
      </div>
    </div>
  );
}
