import React, { useState } from "react";
import { BookOpen, Clock, ExternalLink, FolderGit2, TrendingUp, CheckCircle2 } from "lucide-react";
import { api } from "../api/client";

const STATUS_STYLE = {
  not_started: "bg-slate-100 text-slate-700 border-slate-200",
  in_progress: "bg-amber-50 text-amber-800 border-amber-300",
  completed: "bg-emerald-50 text-emerald-800 border-emerald-300",
};

export default function RoadmapPage({ roadmap, onRoadmapUpdated, onBackToDashboard }) {
  const [updatingKey, setUpdatingKey] = useState(null);
  const [error, setError] = useState("");

  if (!roadmap) {
    return (
      <div className="bg-white border border-slate-200 rounded-2xl p-8 text-center text-sm text-slate-500">
        Select a role from the Dashboard to view its learning & project roadmap.
      </div>
    );
  }

  const handleStatusChange = async (itemType, itemId, status) => {
    const key = `${itemType}:${itemId}`;
    setUpdatingKey(key);
    setError("");
    try {
      const updated = await api.updateProgress({
        student_id: roadmap.student_id,
        role_id: roadmap.role_id,
        item_type: itemType,
        item_id: itemId,
        status,
      });
      onRoadmapUpdated(updated);
    } catch (err) {
      setError(err.message || "Could not update progress");
    } finally {
      setUpdatingKey(null);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header Metrics */}
      <div className="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-slate-900">
            Actionable Roadmap — {roadmap.role_title}
          </h2>
          <p className="text-sm text-slate-600 mt-1">
            Prioritized by role weight, current skill gap, and prerequisite order. Marking skills as{" "}
            <span className="font-semibold text-emerald-700">Completed</span> updates your live skill profile and readiness score.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-4 shrink-0">
          <div className="bg-slate-50 border border-slate-200 rounded-xl px-4 py-2.5 text-center">
            <div className="text-xs text-slate-500">Current Readiness</div>
            <div className="text-xl font-extrabold text-indigo-600">{roadmap.current_readiness_pct}%</div>
          </div>
          <div className="bg-emerald-50 border border-emerald-200 rounded-xl px-4 py-2.5 text-center">
            <div className="text-xs text-emerald-700 flex items-center gap-1 justify-center">
              <TrendingUp className="w-3.5 h-3.5" /> Projected (Ph 1–2)
            </div>
            <div className="text-xl font-extrabold text-emerald-700">{roadmap.projected_readiness_pct}%</div>
          </div>
          <div className="bg-slate-50 border border-slate-200 rounded-xl px-4 py-2.5 text-center">
            <div className="text-xs text-slate-500 flex items-center gap-1 justify-center">
              <Clock className="w-3.5 h-3.5" /> Est. Effort
            </div>
            <div className="text-xl font-extrabold text-slate-800">{roadmap.total_estimated_hours}h</div>
          </div>
        </div>
      </div>

      {error && (
        <div className="bg-rose-50 border border-rose-200 text-rose-800 px-4 py-3 rounded-xl text-sm">
          {error}
        </div>
      )}

      {/* Phased Skill Roadmap */}
      <div className="space-y-5">
        {Object.entries(roadmap.phases).map(([phaseName, items]) => (
          <div key={phaseName} className="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-base font-bold text-slate-900 flex items-center gap-2">
                <BookOpen className="w-4 h-4 text-indigo-600" />
                {phaseName}
              </h3>
              <span className="text-xs font-medium text-slate-500">{items.length} skills</span>
            </div>

            {items.length === 0 ? (
              <p className="text-sm text-slate-500">No gaps remaining in this phase.</p>
            ) : (
              <div className="space-y-3">
                {items.map((item) => {
                  const key = `skill:${item.item_id}`;
                  return (
                    <div
                      key={item.item_id}
                      className="border border-slate-200 rounded-xl p-4 flex flex-col md:flex-row md:items-start justify-between gap-4 bg-slate-50/50"
                    >
                      <div className="space-y-1.5">
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="font-bold text-sm text-slate-900">{item.skill_name}</span>
                          <span className="text-[11px] font-semibold px-2 py-0.5 rounded-full bg-indigo-100 text-indigo-800 uppercase">
                            {item.tier}
                          </span>
                          <span className="text-[11px] text-slate-500">
                            Priority: {item.priority_score}
                          </span>
                        </div>
                        <p className="text-xs text-slate-600">{item.reason}</p>

                        {item.resources?.length > 0 && (
                          <div className="pt-1 flex flex-wrap gap-2">
                            {item.resources.map((res) => (
                              <a
                                key={res.title}
                                href={res.url}
                                target="_blank"
                                rel="noreferrer"
                                className="inline-flex items-center gap-1.5 text-xs bg-white border border-slate-200 hover:border-indigo-400 text-indigo-700 px-2.5 py-1 rounded-lg transition"
                              >
                                <span>{res.title}</span>
                                <span className="text-slate-400">({res.estimated_hours}h)</span>
                                <ExternalLink className="w-3 h-3" />
                              </a>
                            ))}
                          </div>
                        )}
                      </div>

                      <div className="shrink-0">
                        <select
                          disabled={updatingKey === key}
                          value={item.status}
                          onChange={(e) => handleStatusChange("skill", item.item_id, e.target.value)}
                          className={`rounded-xl border px-3 py-1.5 text-xs font-semibold cursor-pointer ${STATUS_STYLE[item.status]}`}
                        >
                          <option value="not_started">Not Started</option>
                          <option value="in_progress">In Progress</option>
                          <option value="completed">Completed</option>
                        </select>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        ))}
      </div>

      {/* Recommended Projects */}
      <div className="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm">
        <h3 className="text-base font-bold text-slate-900 flex items-center gap-2 mb-4">
          <FolderGit2 className="w-4 h-4 text-indigo-600" />
          Recommended Hands-On Projects (High Gap Coverage)
        </h3>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
          {roadmap.recommended_projects.map((proj) => {
            const key = `project:${proj.item_id}`;
            return (
              <div key={proj.item_id} className="border border-slate-200 rounded-2xl p-4 flex flex-col justify-between bg-slate-50/50 space-y-3">
                <div className="space-y-2">
                  <div className="flex items-start justify-between gap-2">
                    <span className="text-[11px] font-semibold text-indigo-700 bg-indigo-50 px-2 py-0.5 rounded-full">
                      {proj.difficulty} • {proj.estimated_hours}h
                    </span>
                    <select
                      disabled={updatingKey === key}
                      value={proj.status}
                      onChange={(e) => handleStatusChange("project", proj.item_id, e.target.value)}
                      className={`rounded-lg border px-2 py-1 text-[11px] font-semibold ${STATUS_STYLE[proj.status]}`}
                    >
                      <option value="not_started">Not Started</option>
                      <option value="in_progress">In Progress</option>
                      <option value="completed">Completed</option>
                    </select>
                  </div>

                  <h4 className="font-bold text-sm text-slate-900">{proj.title}</h4>
                  <p className="text-xs text-slate-600 leading-relaxed">{proj.summary}</p>

                  {proj.missing_skills_addressed?.length > 0 && (
                    <div>
                      <div className="text-[11px] font-semibold text-rose-700 mb-1">Closes Gap Skills:</div>
                      <div className="flex flex-wrap gap-1">
                        {proj.missing_skills_addressed.map((s) => (
                          <span
                            key={s}
                            className="text-[11px] bg-rose-50 text-rose-700 border border-rose-200 px-2 py-0.5 rounded-full"
                          >
                            {s}
                          </span>
                        ))}
                      </div>
                    </div>
                  )}

                  {proj.deliverables?.length > 0 && (
                    <div className="pt-1">
                      <div className="text-[11px] font-semibold text-slate-700 mb-1">Deliverables:</div>
                      <ul className="space-y-1 text-[11px] text-slate-600">
                        {proj.deliverables.map((d) => (
                          <li key={d} className="flex items-start gap-1.5">
                            <CheckCircle2 className="w-3 h-3 text-emerald-600 shrink-0 mt-0.5" />
                            <span>{d}</span>
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      </div>

      <div className="flex justify-start">
        <button
          type="button"
          onClick={onBackToDashboard}
          className="px-4 py-2.5 rounded-xl border border-slate-300 bg-white hover:bg-slate-50 text-sm font-semibold text-slate-700"
        >
          Back to Role Dashboard
        </button>
      </div>
    </div>
  );
}
