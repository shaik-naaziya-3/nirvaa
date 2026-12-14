import React, { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Activity, AlertTriangle, Brain } from "lucide-react";
import { Layout } from "../components/common/Layout";
import { nirvaaApi } from "../api/nirvaaApi";
import type { MlModelInfo, RiskAssessment, SafetySession } from "../types/nirvaa";

export const AiRiskDashboardPage: React.FC = () => {
  const [searchParams] = useSearchParams();
  const [sessions, setSessions] = useState<SafetySession[]>([]);
  const [selectedId, setSelectedId] = useState<string>(searchParams.get("sessionId") || "");
  const [assessments, setAssessments] = useState<RiskAssessment[]>([]);
  const [modelInfo, setModelInfo] = useState<MlModelInfo | null>(null);

  useEffect(() => {
    void (async () => {
      const [sessList, info] = await Promise.all([
        nirvaaApi.listSessions(),
        nirvaaApi.getModelInfo(),
      ]);
      setSessions(sessList);
      setModelInfo(info);
      if (!selectedId && sessList.length > 0) {
        setSelectedId(sessList[0].id);
      }
    })();
  }, [selectedId]);

  useEffect(() => {
    if (!selectedId) return;
    void nirvaaApi.listRiskAssessments(selectedId).then(setAssessments);
  }, [selectedId]);

  const latest = assessments.length > 0 ? assessments[assessments.length - 1] : null;
  const chartData = assessments.map((a, idx) => ({
    step: idx + 1,
    time: new Date(a.created_at).toLocaleTimeString(),
    hybrid: a.risk_score,
    rule: a.rule_score,
    ml: a.ml_risk_score ?? 0,
    confidence: Math.round(a.model_confidence * 100),
    gpsReliability: Math.round(a.gps_reliability * 100),
  }));

  const importanceData = modelInfo
    ? Object.entries(modelInfo.feature_importances)
        .slice(0, 8)
        .map(([feature, importance]) => ({
          feature,
          importance: Number((importance * 100).toFixed(2)),
        }))
    : [];

  return (
    <Layout activeSessionId={selectedId || null}>
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <div className="text-[11px] font-semibold uppercase tracking-[0.16em] text-[#8875FF]">
              Explainable Safety Intelligence
            </div>
            <h1 className="mt-1 text-2xl font-bold text-white sm:text-3xl">
              AI Risk Analysis Dashboard
            </h1>
            <p className="mt-0.5 text-sm text-slate-400">
              Real-time Rule Engine + Scikit-learn Random Forest hybrid scoring with transparent
              confidence calibration.
            </p>
          </div>
          <select
            value={selectedId}
            onChange={(e) => setSelectedId(e.target.value)}
            className="nirvaa-input rounded-xl px-3.5 py-2 text-sm"
          >
            {sessions.map((s) => (
              <option key={s.id} value={s.id}>
                {s.title} ({s.lifecycle_status})
              </option>
            ))}
          </select>
        </div>

        {latest && (
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <div className="nirvaa-card rounded-2xl p-5">
              <div className="text-xs font-medium text-slate-400">Hybrid Risk Score</div>
              <div className="mt-2 text-3xl font-extrabold text-[#16D9D2]">
                {latest.risk_score}
                <span className="text-sm font-normal text-slate-400"> / 100</span>
              </div>
              <div className="mt-1 text-xs font-semibold text-white">{latest.risk_category}</div>
            </div>
            <div className="nirvaa-card rounded-2xl p-5">
              <div className="text-xs font-medium text-slate-400">Rule vs ML Score</div>
              <div className="mt-2 text-2xl font-bold text-white">
                {latest.rule_score} <span className="text-slate-500">/</span>{" "}
                {latest.ml_risk_score ?? "N/A"}
              </div>
              <div className="mt-1 text-xs font-medium text-[#8875FF]">
                Prediction: {latest.ml_prediction}
              </div>
            </div>
            <div className="nirvaa-card rounded-2xl p-5">
              <div className="text-xs font-medium text-slate-400">Model Confidence</div>
              <div className="mt-2 text-3xl font-bold text-emerald-300">
                {(latest.model_confidence * 100).toFixed(0)}%
              </div>
              <div className="mt-1 text-xs text-slate-400">Model: {latest.model_version}</div>
            </div>
            <div className="nirvaa-card rounded-2xl p-5">
              <div className="text-xs font-medium text-slate-400">GPS Reliability</div>
              <div className="mt-2 text-3xl font-bold text-amber-300">
                {(latest.gps_reliability * 100).toFixed(0)}%
              </div>
              <div className="mt-1 text-xs text-slate-400">
                Low GPS reduces confidence, not danger
              </div>
            </div>
          </div>
        )}

        <div className="grid gap-6 lg:grid-cols-2">
          <div className="nirvaa-card rounded-2xl p-5">
            <div className="mb-3 flex items-center gap-2 text-sm font-semibold text-white">
              <Activity className="h-4 w-4 text-[#16D9D2]" />
              Risk Score Timeline (Hybrid vs Rule vs ML)
            </div>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={chartData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                  <XAxis dataKey="step" stroke="#94a3b8" fontSize={11} />
                  <YAxis domain={[0, 100]} stroke="#94a3b8" fontSize={11} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: "#0D1729",
                      borderColor: "#334155",
                      borderRadius: "0.75rem",
                    }}
                  />
                  <Legend />
                  <Line type="monotone" dataKey="hybrid" stroke="#16D9D2" strokeWidth={2.5} name="Hybrid" />
                  <Line type="monotone" dataKey="rule" stroke="#f59e0b" strokeWidth={1.8} name="Rule Engine" />
                  <Line type="monotone" dataKey="ml" stroke="#8875FF" strokeWidth={1.8} name="Random Forest" />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="nirvaa-card rounded-2xl p-5">
            <div className="mb-3 flex items-center gap-2 text-sm font-semibold text-white">
              <Brain className="h-4 w-4 text-[#8875FF]" />
              Random Forest Feature Importances (%)
            </div>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={importanceData} layout="vertical" margin={{ left: 30 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                  <XAxis type="number" stroke="#94a3b8" fontSize={11} />
                  <YAxis dataKey="feature" type="category" width={140} stroke="#94a3b8" fontSize={10} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: "#0D1729",
                      borderColor: "#334155",
                      borderRadius: "0.75rem",
                    }}
                  />
                  <Bar dataKey="importance" fill="#16D9D2" radius={[0, 4, 4, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>

        <div className="grid gap-6 lg:grid-cols-2">
          <div className="nirvaa-card rounded-2xl p-5 space-y-3">
            <h3 className="text-sm font-semibold text-white">Explainable Latest Assessment</h3>
            {latest ? (
              <>
                <p className="text-xs leading-relaxed text-slate-300">
                  {latest.explainable_assessment}
                </p>
                <div className="rounded-xl border border-[#16D9D2]/25 bg-[#050B18]/80 p-3 text-xs text-[#16D9D2]">
                  <strong>Recommended Action:</strong> {latest.recommended_action}
                </div>
                <div>
                  <div className="text-xs font-semibold text-slate-300">Triggered Rules</div>
                  {latest.triggered_rules.length === 0 ? (
                    <p className="mt-1 text-xs text-slate-400">No rules triggered.</p>
                  ) : (
                    <div className="mt-2 space-y-1.5">
                      {latest.triggered_rules.map((r) => (
                        <div
                          key={r.rule_id}
                          className="rounded-xl border border-amber-500/30 bg-amber-950/30 px-3 py-2 text-xs"
                        >
                          <span className="font-semibold text-amber-200">
                            {r.name} (+{r.weight})
                          </span>
                          <div className="text-slate-300">{r.description}</div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </>
            ) : (
              <p className="text-xs text-slate-400">
                No risk assessments recorded for this session yet.
              </p>
            )}
          </div>

          <div className="nirvaa-card rounded-2xl p-5 space-y-3">
            <h3 className="text-sm font-semibold text-white">
              ML Model Evaluation (Synthetic Benchmark)
            </h3>
            {modelInfo && (
              <>
                <div className="flex items-start gap-2 rounded-xl border border-amber-500/30 bg-amber-950/30 p-3 text-[11px] text-amber-200">
                  <AlertTriangle className="h-4 w-4 shrink-0 mt-0.5" />
                  <span>{modelInfo.evaluation_disclaimer}</span>
                </div>
                <div className="grid grid-cols-2 gap-2.5 text-xs sm:grid-cols-4">
                  <div className="rounded-xl border border-slate-800 bg-[#050B18]/80 p-3">
                    <div className="text-slate-400">Accuracy</div>
                    <div className="mt-1 font-bold text-white">
                      {modelInfo.metrics.accuracy ?? "N/A"}
                    </div>
                  </div>
                  <div className="rounded-xl border border-slate-800 bg-[#050B18]/80 p-3">
                    <div className="text-slate-400">Precision</div>
                    <div className="mt-1 font-bold text-white">
                      {modelInfo.metrics.precision_macro ?? "N/A"}
                    </div>
                  </div>
                  <div className="rounded-xl border border-slate-800 bg-[#050B18]/80 p-3">
                    <div className="text-slate-400">Recall</div>
                    <div className="mt-1 font-bold text-white">
                      {modelInfo.metrics.recall_macro ?? "N/A"}
                    </div>
                  </div>
                  <div className="rounded-xl border border-slate-800 bg-[#050B18]/80 p-3">
                    <div className="text-slate-400">Macro F1</div>
                    <div className="mt-1 font-bold text-white">
                      {modelInfo.metrics.f1_macro ?? "N/A"}
                    </div>
                  </div>
                </div>
                {modelInfo.metrics.confusion_matrix && (
                  <div className="text-xs">
                    <div className="mb-1.5 text-slate-400">
                      Confusion Matrix [SAFE, MODERATE_RISK, HIGH_RISK]:
                    </div>
                    <div className="grid grid-cols-3 gap-1.5 max-w-xs text-center">
                      {modelInfo.metrics.confusion_matrix.flat().map((val, idx) => (
                        <div
                          key={idx}
                          className="rounded-lg border border-slate-800 bg-[#050B18] py-1.5 font-mono text-[#16D9D2]"
                        >
                          {val}
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </>
            )}
          </div>
        </div>
      </div>
    </Layout>
  );
};
