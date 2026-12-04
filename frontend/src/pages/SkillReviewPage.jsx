import React, { useMemo, useState } from "react";
import { CheckCircle2, Plus, Trash2, ArrowRight, ShieldCheck } from "lucide-react";
import { api } from "../api/client";

export default function SkillReviewPage({
  profileDraft,
  taxonomySkills,
  existingStudentId,
  onProfileSaved,
  onBack,
}) {
  const [skills, setSkills] = useState(profileDraft.skills || []);
  const [selectedAddSkill, setSelectedAddSkill] = useState("");
  const [selectedProficiency, setSelectedProficiency] = useState("intermediate");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  const ownedIds = useMemo(() => new Set(skills.map((s) => s.skill_id)), [skills]);

  const availableToAdd = useMemo(
    () => taxonomySkills.filter((s) => !ownedIds.has(s.id)),
    [taxonomySkills, ownedIds]
  );

  const groupedSkills = useMemo(() => {
    const groups = {};
    for (const sk of skills) {
      groups[sk.category] = groups[sk.category] || [];
      groups[sk.category].push(sk);
    }
    return groups;
  }, [skills]);

  const handleAddSkill = () => {
    if (!selectedAddSkill) return;
    const meta = taxonomySkills.find((s) => s.id === selectedAddSkill);
    if (!meta) return;

    setSkills((prev) => [
      ...prev,
      {
        skill_id: meta.id,
        skill_name: meta.name,
        category: meta.category,
        proficiency: selectedProficiency,
        source: "manual",
        evidence: "Manually added during skill review",
        confidence: 1.0,
        confirmed: true,
      },
    ]);
    setSelectedAddSkill("");
  };

  const handleUpdateProficiency = (skillId, proficiency) => {
    setSkills((prev) => prev.map((s) => (s.skill_id === skillId ? { ...s, proficiency } : s)));
  };

  const handleToggleConfirm = (skillId) => {
    setSkills((prev) => prev.map((s) => (s.skill_id === skillId ? { ...s, confirmed: !s.confirmed } : s)));
  };

  const handleRemoveSkill = (skillId) => {
    setSkills((prev) => prev.filter((s) => s.skill_id !== skillId));
  };

  const handleSaveAndAnalyze = async () => {
    setSaving(true);
    setError("");
    try {
      const payload = {
        ...profileDraft,
        skills: skills.map((s) => ({
          skill_id: s.skill_id,
          proficiency: s.proficiency,
          source: s.source,
          evidence: s.evidence,
          confidence: s.confidence,
          confirmed: s.confirmed,
        })),
      };

      const saved = existingStudentId
        ? await api.updateProfile(existingStudentId, payload)
        : await api.createProfile(payload);

      onProfileSaved(saved);
    } catch (err) {
      setError(err.message || "Failed to save profile");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <div className="inline-flex items-center gap-1.5 text-xs font-semibold text-emerald-700 bg-emerald-50 px-2.5 py-1 rounded-full mb-2">
            <ShieldCheck className="w-3.5 h-3.5" />
            "No Cap" Skill Verification
          </div>
          <h2 className="text-xl font-bold text-slate-900">Step 2: Review & Verify Extracted Skills</h2>
          <p className="text-sm text-slate-600 mt-1">
            Confirm extracted skills for <span className="font-semibold">{profileDraft.full_name}</span>, adjust proficiency, or add missing competencies before gap analysis.
          </p>
        </div>
        <div className="text-right shrink-0">
          <div className="text-2xl font-bold text-indigo-600">{skills.filter((s) => s.confirmed).length}</div>
          <div className="text-xs text-slate-500">Confirmed Skills</div>
        </div>
      </div>

      {error && (
        <div className="bg-rose-50 border border-rose-200 text-rose-800 px-4 py-3 rounded-xl text-sm">
          {error}
        </div>
      )}

      <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-sm">
        <h3 className="text-sm font-semibold text-slate-800 mb-3">Add a Skill Manually from Canonical Taxonomy</h3>
        <div className="flex flex-col sm:flex-row gap-3">
          <select
            value={selectedAddSkill}
            onChange={(e) => setSelectedAddSkill(e.target.value)}
            className="flex-1 rounded-xl border border-slate-300 px-3 py-2 text-sm bg-white focus:outline-none focus:ring-2 focus:ring-indigo-500"
          >
            <option value="">Select a skill to add...</option>
            {availableToAdd.map((s) => (
              <option key={s.id} value={s.id}>
                [{s.category}] {s.name}
              </option>
            ))}
          </select>
          <select
            value={selectedProficiency}
            onChange={(e) => setSelectedProficiency(e.target.value)}
            className="rounded-xl border border-slate-300 px-3 py-2 text-sm bg-white"
          >
            <option value="beginner">Beginner</option>
            <option value="intermediate">Intermediate</option>
            <option value="advanced">Advanced</option>
          </select>
          <button
            type="button"
            onClick={handleAddSkill}
            disabled={!selectedAddSkill}
            className="inline-flex items-center justify-center gap-1.5 px-4 py-2 rounded-xl bg-slate-900 hover:bg-slate-800 disabled:opacity-40 text-white text-sm font-semibold transition"
          >
            <Plus className="w-4 h-4" /> Add Skill
          </button>
        </div>
      </div>

      {Object.keys(groupedSkills).length === 0 ? (
        <div className="bg-white border border-slate-200 rounded-2xl p-8 text-center text-slate-500 text-sm">
          No skills added yet. Add skills above or go back to upload/paste a resume.
        </div>
      ) : (
        <div className="space-y-4">
          {Object.entries(groupedSkills).map(([category, items]) => (
            <div key={category} className="bg-white border border-slate-200 rounded-2xl p-5 shadow-sm">
              <h3 className="text-sm font-bold text-slate-800 mb-3 flex items-center justify-between">
                <span>{category}</span>
                <span className="text-xs font-medium text-slate-500">{items.length} skills</span>
              </h3>
              <div className="divide-y divide-slate-100">
                {items.map((sk) => (
                  <div
                    key={sk.skill_id}
                    className="py-3 flex flex-col sm:flex-row sm:items-center justify-between gap-3"
                  >
                    <div className="flex items-start gap-3">
                      <button
                        type="button"
                        onClick={() => handleToggleConfirm(sk.skill_id)}
                        title="Toggle confirmation"
                        className={`mt-0.5 transition ${
                          sk.confirmed ? "text-emerald-600" : "text-slate-300"
                        }`}
                      >
                        <CheckCircle2 className="w-5 h-5" />
                      </button>
                      <div>
                        <div className="font-semibold text-sm text-slate-900">
                          {sk.skill_name}
                          <span className="ml-2 text-xs font-normal text-slate-500">
                            ({Math.round((sk.confidence || 1) * 100)}% conf.)
                          </span>
                        </div>
                        <div className="text-xs text-slate-500 mt-0.5">{sk.evidence}</div>
                      </div>
                    </div>

                    <div className="flex items-center gap-2 self-end sm:self-center">
                      <select
                        value={sk.proficiency}
                        onChange={(e) => handleUpdateProficiency(sk.skill_id, e.target.value)}
                        className="rounded-lg border border-slate-300 px-2.5 py-1 text-xs bg-white"
                      >
                        <option value="beginner">Beginner</option>
                        <option value="intermediate">Intermediate</option>
                        <option value="advanced">Advanced</option>
                      </select>
                      <button
                        type="button"
                        onClick={() => handleRemoveSkill(sk.skill_id)}
                        className="p-1.5 text-slate-400 hover:text-rose-600 rounded-lg hover:bg-rose-50 transition"
                        title="Remove skill"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          ))}
        </div>
      )}

      <div className="flex items-center justify-between">
        <button
          type="button"
          onClick={onBack}
          className="px-4 py-2.5 rounded-xl border border-slate-300 bg-white hover:bg-slate-50 text-sm font-semibold text-slate-700"
        >
          Back to Input
        </button>
        <button
          type="button"
          onClick={handleSaveAndAnalyze}
          disabled={saving || skills.filter((s) => s.confirmed).length === 0}
          className="inline-flex items-center gap-2 px-6 py-3 rounded-xl bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 text-white text-sm font-semibold shadow-sm transition"
        >
          {saving ? "Saving & Analyzing..." : "Run Skill-Gap Analysis"}
          <ArrowRight className="w-4 h-4" />
        </button>
      </div>
    </div>
  );
}
