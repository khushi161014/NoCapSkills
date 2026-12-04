import React, { useState } from "react";
import { FileText, Sparkles, Upload, AlertTriangle, ArrowRight } from "lucide-react";
import { api } from "../api/client";

const SAMPLE_DS_RESUME = `SUMMARY
Undergraduate CSE - Data Science student focused on Python analytics, data cleaning, and building explainable ML projects.

TECHNICAL SKILLS
Python, SQL, Pandas, NumPy, Matplotlib, Excel, Git, Communication, Problem Solving

PROJECTS
Student Attendance & Dropout EDA: Cleaned 15,000+ rows with Pandas, conducted exploratory data analysis, and built visual dashboards.
Heart Risk Baseline Classifier: Built a logistic regression baseline in Scikit-learn with train/test split evaluation.

CERTIFICATIONS
Kaggle Pandas & Data Visualization Micro-Courses`;

export default function OnboardingPage({ roles, initialProfile, onParsedAndReady }) {
  const [fullName, setFullName] = useState(initialProfile?.full_name || "");
  const [email, setEmail] = useState(initialProfile?.email || "");
  const [branch, setBranch] = useState(initialProfile?.branch || "CSE - Data Science");
  const [semester, setSemester] = useState(initialProfile?.semester || 5);
  const [cgpa, setCgpa] = useState(initialProfile?.cgpa || "");
  const [targetRoleId, setTargetRoleId] = useState(initialProfile?.target_role_id || "data_scientist");
  const [interestsText, setInterestsText] = useState(
    (initialProfile?.interests || ["data", "machine learning", "analytics"]).join(", ")
  );
  const [domainsText, setDomainsText] = useState(
    (initialProfile?.preferred_domains || ["Data Science & ML"]).join(", ")
  );
  const [certificationsText, setCertificationsText] = useState(
    (initialProfile?.certifications || []).join(", ")
  );
  const [projectsSummary, setProjectsSummary] = useState(initialProfile?.projects_summary || "");
  const [resumeFile, setResumeFile] = useState(null);
  const [rawResumeText, setRawResumeText] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [warnings, setWarnings] = useState([]);

  const handleLoadSample = () => {
    setFullName("Khushi Thakur");
    setEmail("khushi.ds@oistbpl.edu.in");
    setBranch("CSE - Data Science");
    setSemester(5);
    setCgpa("8.5");
    setTargetRoleId("data_scientist");
    setInterestsText("data, machine learning, analytics, visualization");
    setDomainsText("Data Science & ML, Data & Analytics");
    setCertificationsText("Kaggle Pandas Micro-Course, NPTEL Python for Data Science");
    setProjectsSummary("Built Student Dropout EDA & baseline Scikit-learn classifier.");
    setRawResumeText(SAMPLE_DS_RESUME);
    setResumeFile(null);
    setError("");
    setWarnings([]);
  };

  const handleExtractAndContinue = async (e) => {
    e.preventDefault();
    if (!fullName.trim()) {
      setError("Please enter your full name.");
      return;
    }

    setLoading(true);
    setError("");
    setWarnings([]);

    try {
      let extractedSkills = [];
      let rawTextCaptured = rawResumeText;
      let parseMeta = null;

      if (resumeFile || rawResumeText.trim()) {
        const parsed = await api.parseResume({
          file: resumeFile,
          rawText: resumeFile ? null : rawResumeText,
        });
        parseMeta = parsed;
        if (parsed.warnings?.length) {
          setWarnings(parsed.warnings);
        }
        rawTextCaptured = parsed.raw_text_preview || rawResumeText;
        extractedSkills = parsed.extracted_skills.map((s) => ({
          skill_id: s.skill_id,
          skill_name: s.skill_name,
          category: s.category,
          proficiency: s.match_type === "exact" ? "intermediate" : "beginner",
          source: `resume_${s.source_section}`,
          evidence: s.evidence,
          confidence: s.confidence,
          confirmed: true,
        }));
      }

      const profileDraft = {
        full_name: fullName.trim(),
        email: email.trim() || null,
        degree: "B.Tech",
        branch: branch.trim() || "CSE - Data Science",
        semester: Number(semester) || 5,
        cgpa: cgpa ? Number(cgpa) : null,
        target_role_id: targetRoleId || null,
        interests: interestsText
          .split(",")
          .map((s) => s.trim())
          .filter(Boolean),
        preferred_domains: domainsText
          .split(",")
          .map((s) => s.trim())
          .filter(Boolean),
        certifications: certificationsText
          .split(",")
          .map((s) => s.trim())
          .filter(Boolean),
        projects_summary: projectsSummary.trim(),
        raw_resume_text: rawTextCaptured,
        skills: extractedSkills,
      };

      onParsedAndReady(profileDraft, parseMeta);
    } catch (err) {
      setError(err.message || "Failed to parse resume.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between bg-white border border-slate-200 rounded-2xl p-6 shadow-sm">
        <div>
          <h2 className="text-xl font-bold text-slate-900">Step 1: Student Profile & Resume Input</h2>
          <p className="text-sm text-slate-600 mt-1">
            Upload your resume PDF or paste text. NoCapSkills extracts verifiable skills with source evidence—never guessing or predicting your career.
          </p>
        </div>
        <button
          type="button"
          onClick={handleLoadSample}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-indigo-50 text-indigo-700 hover:bg-indigo-100 text-sm font-semibold transition shrink-0"
        >
          <Sparkles className="w-4 h-4" />
          Load Demo Student
        </button>
      </div>

      {error && (
        <div className="bg-rose-50 border border-rose-200 text-rose-800 px-4 py-3 rounded-xl text-sm">
          {error}
        </div>
      )}

      {warnings.length > 0 && (
        <div className="bg-amber-50 border border-amber-200 text-amber-800 px-4 py-3 rounded-xl text-sm flex gap-2">
          <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5" />
          <div>{warnings.join(" ")}</div>
        </div>
      )}

      <form onSubmit={handleExtractAndContinue} className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm space-y-4">
          <h3 className="text-base font-semibold text-slate-800">Academic & Preference Details</h3>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-medium text-slate-600 mb-1">Full Name *</label>
              <input
                type="text"
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                placeholder="e.g. Khushi Thakur"
                className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
                required
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-600 mb-1">Email (optional)</label>
              <input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="student@college.edu"
                className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
              />
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div className="sm:col-span-1">
              <label className="block text-xs font-medium text-slate-600 mb-1">Branch</label>
              <input
                type="text"
                value={branch}
                onChange={(e) => setBranch(e.target.value)}
                className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-600 mb-1">Semester</label>
              <input
                type="number"
                min={1}
                max={10}
                value={semester}
                onChange={(e) => setSemester(e.target.value)}
                className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-600 mb-1">CGPA</label>
              <input
                type="number"
                step="0.01"
                min={0}
                max={10}
                value={cgpa}
                onChange={(e) => setCgpa(e.target.value)}
                placeholder="8.5"
                className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">Primary Target Role</label>
            <select
              value={targetRoleId}
              onChange={(e) => setTargetRoleId(e.target.value)}
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm bg-white focus:outline-none focus:ring-2 focus:ring-indigo-500"
            >
              {roles.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.title} ({r.domain})
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">
              Interests (comma-separated, used for preference alignment)
            </label>
            <input
              type="text"
              value={interestsText}
              onChange={(e) => setInterestsText(e.target.value)}
              placeholder="data, machine learning, backend, cloud"
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">Preferred Domains</label>
            <input
              type="text"
              value={domainsText}
              onChange={(e) => setDomainsText(e.target.value)}
              placeholder="Data Science & ML, Software Engineering"
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">Certifications (comma-separated)</label>
            <input
              type="text"
              value={certificationsText}
              onChange={(e) => setCertificationsText(e.target.value)}
              placeholder="AWS Cloud Practitioner, Kaggle Pandas"
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
            />
          </div>
        </div>

        <div className="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm flex flex-col justify-between space-y-4">
          <div className="space-y-4">
            <h3 className="text-base font-semibold text-slate-800">Resume Upload or Text Input</h3>

            <label className="flex flex-col items-center justify-center border-2 border-dashed border-slate-300 hover:border-indigo-400 rounded-xl p-6 cursor-pointer bg-slate-50 transition">
              <Upload className="w-8 h-8 text-indigo-500 mb-2" />
              <span className="text-sm font-medium text-slate-700">
                {resumeFile ? resumeFile.name : "Click to upload Resume PDF"}
              </span>
              <span className="text-xs text-slate-500 mt-1">
                Layout-aware parsing via pdfplumber + PyPDF2 fallback
              </span>
              <input
                type="file"
                accept=".pdf"
                className="hidden"
                onChange={(e) => setResumeFile(e.target.files?.[0] || null)}
              />
            </label>

            {resumeFile && (
              <div className="flex items-center justify-between text-xs bg-indigo-50 text-indigo-800 px-3 py-2 rounded-lg">
                <span className="flex items-center gap-1.5">
                  <FileText className="w-3.5 h-3.5" /> Selected: {resumeFile.name}
                </span>
                <button
                  type="button"
                  onClick={() => setResumeFile(null)}
                  className="underline font-medium"
                >
                  Clear
                </button>
              </div>
            )}

            <div>
              <label className="block text-xs font-medium text-slate-600 mb-1">
                Or Paste Resume / Project Text Directly
              </label>
              <textarea
                rows={8}
                value={rawResumeText}
                onChange={(e) => setRawResumeText(e.target.value)}
                placeholder="Paste your resume sections (Skills, Projects, Experience, Certifications)..."
                className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500 font-mono"
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-600 mb-1">
                Short Project Highlights (optional)
              </label>
              <input
                type="text"
                value={projectsSummary}
                onChange={(e) => setProjectsSummary(e.target.value)}
                placeholder="e.g. Built FastAPI student portal and retail EDA notebook"
                className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full inline-flex items-center justify-center gap-2 rounded-xl bg-indigo-600 hover:bg-indigo-700 disabled:opacity-60 text-white font-semibold py-3 px-5 text-sm shadow-sm transition"
          >
            {loading ? "Extracting & Normalizing Skills..." : "Extract Skills & Review Profile"}
            <ArrowRight className="w-4 h-4" />
          </button>
        </div>
      </form>
    </div>
  );
}
