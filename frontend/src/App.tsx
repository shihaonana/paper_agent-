import { useMemo, useState, type FormEvent } from "react";

type Author = {
  name: string;
  affiliation?: string | null;
};

type Paper = {
  title: string;
  abstract?: string | null;
  authors: Author[];
  year?: number | null;
  venue?: string | null;
  doi?: string | null;
  url?: string | null;
  pdf_url?: string | null;
  citation_count?: number | null;
  source?: string | null;
  quartile_or_rank?: string | null;
  relevance_score?: number | null;
  local_pdf_path?: string | null;
  parsed_text?: string | null;
  cluster_label?: number | null;
};

type Analysis = {
  title: string;
  quartile_or_rank?: string | null;
  authors: string[];
  citation_format?: string | null;
  citation_apa?: string | null;
  citation_ieee?: string | null;
  citation_gbt?: string | null;
  bibtex_key?: string | null;
  in_text_citation?: string | null;
  problem_statement?: string | null;
  solution_method?: string | null;
  innovation_points: string[];
  experiment_methods: string[];
  datasets: string[];
  results?: string | null;
  limitations?: string | null;
  ai_score?: number | null;
  ai_comment?: string | null;
};

type RunResponse = {
  logs: string[];
  papers: Paper[];
  analyses: (Analysis | null)[];
  qa_answer?: string | null;
  output_excel_path?: string | null;
  bibtex_path?: string | null;
};

type FormState = {
  topic: string;
  user_goal: string;
  question: string;
  output_language: string;
  output_depth: string;
  citation_style: string;
  output_format: string;
};

const DEFAULT_FORM: FormState = {
  topic: "",
  user_goal: "",
  question: "",
  output_language: "zh",
  output_depth: "standard",
  citation_style: "author_year",
  output_format: "markdown"
};

export default function App() {
  const [form, setForm] = useState<FormState>(DEFAULT_FORM);
  const [loading, setLoading] = useState<boolean>(false);
  const [result, setResult] = useState<RunResponse | null>(null);
  const [error, setError] = useState<string>("");

  const canSubmit = useMemo(() => form.topic.trim().length > 0, [form.topic]);

  function updateField<K extends keyof FormState>(key: K, value: FormState[K]) {
    setForm((prev) => ({
      ...prev,
      [key]: value
    }));
  }

  async function handleSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (!canSubmit) return;

    setLoading(true);
    setError("");
    setResult(null);

    try {
      const response = await fetch("/api/run", {
        method: "POST",
        headers: {
          "Content-Type": "application/json"
        },
        body: JSON.stringify({
          topic: form.topic.trim(),
          user_goal: form.user_goal.trim() || null,
          question: form.question.trim() || null,
          output_language: form.output_language,
          output_depth: form.output_depth,
          citation_style: form.citation_style,
          output_format: form.output_format
        })
      });

      if (!response.ok) {
        let detail = "Request failed";
        try {
          const errorData = await response.json();
          detail = errorData.detail || detail;
        } catch {
          // ignore
        }
        throw new Error(detail);
      }

      const data: RunResponse = await response.json();
      setResult(data);
    } catch (err: unknown) {
      const message = err instanceof Error ? err.message : "未知错误";
      setError(message);
    } finally {
      setLoading(false);
    }
  }

  function handleReset() {
    setForm(DEFAULT_FORM);
    setResult(null);
    setError("");
  }

  return (
    <div className="app-shell">
      <aside className="left-panel">
        <h1>Paper Agent</h1>
        <p className="subtext">论文助手</p>

        <form onSubmit={handleSubmit} className="form">
          <label>
            论文主题
            <input
              type="text"
              value={form.topic}
              onChange={(e) => updateField("topic", e.target.value)}
              placeholder="例如：large language model agents"
            />
          </label>

          <label>
            任务目标
            <textarea
              value={form.user_goal}
              onChange={(e) => updateField("user_goal", e.target.value)}
              placeholder="例如：帮我生成 related work，详细一点"
              rows={4}
            />
          </label>

          <label>
            智能问答内容
            <textarea
              value={form.question}
              onChange={(e) => updateField("question", e.target.value)}
              placeholder="例如：请总结这个领域还有哪些问题没解决好"
              rows={4}
            />
          </label>

          <div className="grid-2">
            <label>
              输出语言
              <select
                value={form.output_language}
                onChange={(e) => updateField("output_language", e.target.value)}
              >
                <option value="zh">中文</option>
                <option value="en">English</option>
              </select>
            </label>

            <label>
              输出深度
              <select
                value={form.output_depth}
                onChange={(e) => updateField("output_depth", e.target.value)}
              >
                <option value="brief">简版</option>
                <option value="standard">标准版</option>
                <option value="deep">深度版</option>
              </select>
            </label>

            <label>
              引用风格
              <select
                value={form.citation_style}
                onChange={(e) => updateField("citation_style", e.target.value)}
              >
                <option value="author_year">作者年份式</option>
                <option value="numeric">编号式</option>
              </select>
            </label>

            <label>
              输出格式
              <select
                value={form.output_format}
                onChange={(e) => updateField("output_format", e.target.value)}
              >
                <option value="markdown">Markdown</option>
                <option value="plain_text">纯文本</option>
              </select>
            </label>
          </div>

          <div className="button-row">
            <button type="submit" disabled={!canSubmit || loading}>
              {loading ? "运行中..." : "开始运行"}
            </button>
            <button type="button" onClick={handleReset} disabled={loading}>
              重置
            </button>
          </div>
        </form>

        {error && <div className="error-box">{error}</div>}
      </aside>

      <main className="right-panel">
        {!result && !loading && (
          <div className="placeholder">
            提交任务后，这里会显示工作流日志、检索论文、结构化分析结果和最终输出。
          </div>
        )}

        {loading && (
          <section className="card">
            <h2>正在运行</h2>
            <p>后端正在执行工作流，请稍候。</p>
          </section>
        )}

        {result && (
          <>
            <section className="card">
              <h2>工作流日志</h2>
              {result.logs.length > 0 ? (
                <ol>
                  {result.logs.map((log, idx) => (
                    <li key={`${log}-${idx}`}>{log}</li>
                  ))}
                </ol>
              ) : (
                <p>暂无日志。</p>
              )}
            </section>

            <section className="card">
              <h2>文件下载</h2>
              <div className="download-row">
                {result.output_excel_path ? (
                  <a
                    className="download-btn"
                    href={`/api/download/excel?path=${encodeURIComponent(result.output_excel_path)}`}
                    target="_blank"
                    rel="noreferrer"
                  >
                    下载 Excel
                  </a>
                ) : (
                  <span>暂无 Excel 文件</span>
                )}

                {result.bibtex_path ? (
                  <a
                    className="download-btn"
                    href={`/api/download/bibtex?path=${encodeURIComponent(result.bibtex_path)}`}
                    target="_blank"
                    rel="noreferrer"
                  >
                    下载 BibTeX
                  </a>
                ) : (
                  <span>暂无 BibTeX 文件</span>
                )}
              </div>
            </section>

            <section className="card">
              <h2>检索结果</h2>
              {result.papers.length > 0 ? (
                <div className="paper-list">
                  {result.papers.map((paper, idx) => (
                    <div key={`${paper.title}-${idx}`} className="paper-item">
                      <h3>{paper.title}</h3>
                      <p>
                        <strong>作者：</strong>
                        {paper.authors?.map((a) => a.name).join(", ") || "Unknown"}
                      </p>
                      <p>
                        <strong>年份：</strong>
                        {paper.year ?? "-"}
                      </p>
                      <p>
                        <strong>来源：</strong>
                        {paper.source ?? "-"}
                      </p>
                      <p>
                        <strong>Venue：</strong>
                        {paper.venue ?? "-"}
                      </p>
                      <p>
                        <strong>相关性：</strong>
                        {paper.relevance_score ?? "-"}
                      </p>
                      <p>
                        <strong>聚类编号：</strong>
                        {paper.cluster_label ?? "-"}
                      </p>
                      {paper.url && (
                        <p>
                          <a href={paper.url} target="_blank" rel="noreferrer">
                            打开论文链接
                          </a>
                        </p>
                      )}
                    </div>
                  ))}
                </div>
              ) : (
                <p>暂无检索结果。</p>
              )}
            </section>

            <section className="card">
              <h2>分析结果</h2>
              {result.analyses.some((item) => item !== null) ? (
                <div className="analysis-list">
                  {result.analyses.map((analysis, idx) => {
                    if (!analysis) return null;

                    return (
                      <div key={`${analysis.title}-${idx}`} className="analysis-item">
                        <h3>{analysis.title}</h3>
                        <p>
                          <strong>问题：</strong>
                          {analysis.problem_statement || "-"}
                        </p>
                        <p>
                          <strong>方法：</strong>
                          {analysis.solution_method || "-"}
                        </p>
                        <p>
                          <strong>创新点：</strong>
                          {analysis.innovation_points?.join("；") || "-"}
                        </p>
                        <p>
                          <strong>实验手段：</strong>
                          {analysis.experiment_methods?.join("；") || "-"}
                        </p>
                        <p>
                          <strong>数据集：</strong>
                          {analysis.datasets?.join("；") || "-"}
                        </p>
                        <p>
                          <strong>结果：</strong>
                          {analysis.results || "-"}
                        </p>
                        <p>
                          <strong>局限性：</strong>
                          {analysis.limitations || "-"}
                        </p>
                        <p>
                          <strong>AI评分：</strong>
                          {analysis.ai_score ?? "-"}
                        </p>
                        <p>
                          <strong>AI评价：</strong>
                          {analysis.ai_comment || "-"}
                        </p>
                      </div>
                    );
                  })}
                </div>
              ) : (
                <p>暂无分析结果。</p>
              )}
            </section>

            <section className="card">
              <h2>最终输出</h2>
              <pre className="answer-box">{result.qa_answer || "无输出"}</pre>
            </section>
          </>
        )}
      </main>
    </div>
  );
}