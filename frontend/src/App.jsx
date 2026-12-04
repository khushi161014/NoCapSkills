import React, { useEffect, useState } from "react";
import { BarChart3, CheckSquare, FileUp, Map, ShieldCheck } from "lucide-react";
import { api } from "./api/client";
import OnboardingPage from "./pages/OnboardingPage";
import SkillReviewPage from "./pages/SkillReviewPage";
import DashboardPage from "./pages/DashboardPage";
import RoadmapPage from "./pages/RoadmapPage";

const STEPS = [
  { id: "onboarding", label: "1. Profile & Resume", Icon: FileUp },
  { id: "review", label: "2. Skill Verification", Icon: CheckSquare },
  { id: "dashboard", label: "3. Gap & Role Fit", Icon: BarChart3 },
  { id: "roadmap", label: "4. Learning Roadmap", Icon: Map },
];

export default function App() {
  const [step, setStep] = useState("onboarding");
  const [roles, setRoles] = useState([]);
  const [taxonomySkills, setTaxonomySkills] = useState([]);
  const [profileDraft, setProfileDraft] = useState(null);
  const [savedProfile, setSavedProfile] = useState(null);
  const [analysis, setAnalysis] = useState(null);
  const [roadmap, setRoadmap] = useState(null);
  const [bootError, setBootError] = useState("");

  useEffect(() => {
    Promise.all([api.listRoles(), api.listSkills()])
      .then(([rolesData, skillsData]) => {
        setRoles(rolesData);
        setTaxonomySkills(skillsData);
      })
      .catch((err) => {
        setBootError(`Unable to connect to NoCapSkills backend API: ${err.message}`);
      });
  }, []);

  const handleParsedAndReady = (draft) => {
    setProfileDraft(draft);
    setStep("review");
  };

  const handleProfileSaved = async (profile) => {
    setSavedProfile(profile);
    const analysisData = await api.analyzeStudent(profile.id, profile.target_role_id);
    setAnalysis(analysisData);
    setStep("dashboard");
  };

  const handleSelectRole = async (roleId) => {
    if (!savedProfile) return;
    const analysisData = await api.analyzeStudent(savedProfile.id, roleId);
    setAnalysis(analysisData);
  };

  const handleOpenRoadmap = async (roleId) => {
    if (!savedProfile) return;
    const targetRoleId = roleId || analysis?.selected_role_analysis?.role_id;
    if (!targetRoleId) return;
    const roadmapData = await api.getRoadmap(savedProfile.id, targetRoleId);
    setRoadmap(roadmapData);
    setStep("roadmap");
  };

  const handleRoadmapUpdated = async (updatedRoadmap) => {
    setRoadmap(updatedRoadmap);
    if (savedProfile) {
      const refreshedAnalysis = await api.analyzeStudent(savedProfile.id, updatedRoadmap.role_id);
      setAnalysis(refreshedAnalysis);
    }
  };

  const canVisit = (targetStep) => {
    if (targetStep === "onboarding") return true;
    if (targetStep === "review") return Boolean(profileDraft);
    if (targetStep === "dashboard") return Boolean(analysis);
    if (targetStep === "roadmap") return Boolean(roadmap);
    return false;
  };

  return (
    <div className="min-h-screen flex flex-col bg-slate-50">
      <header className="bg-white border-b border-slate-200 sticky top-0 z-20">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 py-4 flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-indigo-600 text-white flex items-center justify-center shadow-sm">
              <ShieldCheck className="w-6 h-6" />
            </div>
            <div>
              <h1 className="text-lg font-extrabold tracking-tight text-slate-900">
                NoCapSkills
              </h1>
              <p className="text-xs text-slate-500">Skill Data that doesn&apos;t lie • SIH PS-134</p>
            </div>
          </div>

          <nav className="flex flex-wrap gap-1.5">
            {STEPS.map(({ id, label, Icon }) => {
              const active = step === id;
              const enabled = canVisit(id);
              return (
                <button
                  key={id}
                  type="button"
                  disabled={!enabled}
                  onClick={() => setStep(id)}
                  className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-semibold transition ${
                    active
                      ? "bg-indigo-600 text-white shadow-sm"
                      : enabled
                      ? "bg-slate-100 text-slate-700 hover:bg-slate-200"
                      : "bg-slate-50 text-slate-300 cursor-not-allowed"
                  }`}
                >
                  <Icon className="w-3.5 h-3.5" />
                  {label}
                </button>
              );
            })}
          </nav>
        </div>
      </header>

      <main className="flex-1 max-w-6xl w-full mx-auto px-4 sm:px-6 py-6">
        {bootError && (
          <div className="mb-6 bg-rose-50 border border-rose-200 text-rose-800 px-4 py-3 rounded-xl text-sm">
            {bootError}
          </div>
        )}

        {step === "onboarding" && (
          <OnboardingPage
            roles={roles}
            initialProfile={profileDraft}
            onParsedAndReady={handleParsedAndReady}
          />
        )}

        {step === "review" && profileDraft && (
          <SkillReviewPage
            profileDraft={profileDraft}
            taxonomySkills={taxonomySkills}
            existingStudentId={savedProfile?.id}
            onProfileSaved={handleProfileSaved}
            onBack={() => setStep("onboarding")}
          />
        )}

        {step === "dashboard" && (
          <DashboardPage
            analysis={analysis}
            onSelectRole={handleSelectRole}
            onOpenRoadmap={handleOpenRoadmap}
          />
        )}

        {step === "roadmap" && (
          <RoadmapPage
            roadmap={roadmap}
            onRoadmapUpdated={handleRoadmapUpdated}
            onBackToDashboard={() => setStep("dashboard")}
          />
        )}
      </main>
    </div>
  );
}
