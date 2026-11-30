import { useEffect, useRef, useState } from 'react'
import {
  ArrowRight,
  BookOpen,
  ChevronRight,
  CircleCheck,
  Lightbulb,
  Link2,
  MessageSquareText,
  Mic,
  PenLine,
  ShieldAlert,
  Sparkles,
  SpellCheck,
  Target,
  TrendingUp,
  TriangleAlert,
  Trophy,
  WandSparkles,
} from 'lucide-react'
import { api } from '../api'
import { AiStatusBadge } from '../components/AiTabs'
import { useToast } from '../components/feedback'
import Hero from '../components/Hero'
import {
  Badge,
  EmptyState,
  ErrorBox,
  ProgressBar,
  Ring,
  ScoreChip,
  Segmented,
  Spinner,
  StatCard,
  fmtDateTime,
  fmtScore,
  scoreTone,
  useAsync,
} from '../components/ui'
import { tx, locale } from '../i18n'

// Lượt Task 2 chấm theo band 9; lượt cũ (trước khi đổi) chấm thang 10 nên giữ nhãn cũ
const CRITERIA_TASK2 = [
  ['development', tx('Trả lời đề (TR)')],
  ['coherence', tx('Mạch lạc (CC)')],
  ['vocabulary', tx('Vốn từ (LR)')],
  ['grammar', tx('Ngữ pháp (GRA)')],
]
const CRITERIA_OLD = [
  ['grammar', tx('Ngữ pháp')],
  ['vocabulary', tx('Từ vựng')],
  ['coherence', tx('Mạch lạc')],
  ['development', tx('Triển khai ý')],
]
const isTask2 = (analysis) => analysis?.framework === 'ielts_task2'
const fmtBand = (v) => (v === null || v === undefined ? '—' : Number(v).toFixed(1))

const PROVIDER = {
  gemini: { label: tx('AI chấm'), tone: 'blue' },
  rules: { label: tx('Ước lượng theo luật'), tone: 'gray' },
}

const RING_COLOR = { green: '#059669', amber: '#d97706', red: '#e11d48' }

const MIN_CHARS = 20
const MAX_CHARS = 4000

const shortDate = (iso) => new Date(iso).toLocaleDateString(locale, { day: '2-digit', month: '2-digit' })

function ScoreBar({ label, value, max }) {
  return (
    <div>
      <div className="mb-1 flex items-baseline justify-between text-sm">
        <span className="text-slate-600">{label}</span>
        <span className="font-semibold tabular-nums text-slate-900">{fmtScore(value)}</span>
      </div>
      <ProgressBar value={value / max} tone={scoreTone(value, max)} label={tx('{0}: {1} trên {2}', [label, fmtScore(value), max])} />
    </div>
  )
}

// Nhận xét từng tiêu chí: lý do, trích dẫn làm căn cứ và việc cần làm để lên band
function CriteriaNotes({ analysis }) {
  const notes = CRITERIA_TASK2.filter(([key]) => analysis.comments?.[key] || analysis.next_steps?.[key])
  if (!notes.length) return null
  return (
    <div className="grid gap-3 md:grid-cols-2">
      {notes.map(([key, label]) => (
        <div key={key} className="rounded-xl border border-slate-200 px-3.5 py-3 text-sm">
          <div className="flex items-baseline justify-between gap-2 font-semibold text-slate-900">
            <span>{label}</span>
            <span className="tabular-nums">{fmtScore(analysis.scores[key])}</span>
          </div>
          {analysis.comments?.[key] && <p className="mt-1 text-slate-600">{analysis.comments[key]}</p>}
          {(analysis.evidence?.[key] || []).map((quote) => (
            <p key={quote} className="mt-1 border-l-2 border-slate-200 pl-2 text-xs italic text-slate-500">
              “{quote.replace(/^["“”']+|["“”']+$/g, '')}”
            </p>
          ))}
          {analysis.next_steps?.[key] && (
            <p className="mt-1.5 text-brand-700">
              <span className="font-semibold">{tx('Để lên band: ')}</span>
              {analysis.next_steps[key]}
            </p>
          )}
        </div>
      ))}
    </div>
  )
}

// Kết quả chấm: band theo tiêu chí, lỗi kèm câu sửa, gợi ý. Lượt cũ chưa có analysis thì hiện bản chữ.
function Result({ item }) {
  const provider = PROVIDER[item.provider] || PROVIDER.rules
  const a = item.analysis
  if (!a) {
    return <pre className="whitespace-pre-wrap font-sans text-sm text-slate-700">{item.feedback}</pre>
  }
  const task2 = isTask2(a)
  const max = task2 ? 9 : 10
  const hasOverall = item.overall !== null && item.overall !== undefined
  return (
    <div className="space-y-5">
      {task2 && (
        <p className="text-sm text-slate-500">
          {tx('Đề: ')}
          <span className="font-medium text-slate-700">{a.prompt_title}</span>
          {tx(' · {0} từ', [a.word_count])}
        </p>
      )}
      <div className="flex flex-wrap items-center gap-x-8 gap-y-4">
        {hasOverall && (
          <Ring
            compact
            value={item.overall / max}
            color={RING_COLOR[scoreTone(item.overall, max)]}
            label={task2 ? tx('Band tổng') : tx('Điểm tổng')}
            display={task2 ? fmtBand(item.overall) : fmtScore(item.overall)}
            caption={task2 ? tx('Thang band 9') : tx('Thang điểm 10')}
          />
        )}
        <div className="grid min-w-[16rem] flex-1 gap-x-6 gap-y-3 sm:grid-cols-2">
          {(task2 ? CRITERIA_TASK2 : CRITERIA_OLD)
            .filter(([key]) => a.scores[key] !== undefined)
            .map(([key, label]) => (
              <ScoreBar key={key} label={label} value={a.scores[key]} max={max} />
            ))}
        </div>
      </div>

      {a.off_topic && (
        <p className="flex items-start gap-2 rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-sm text-rose-700">
          <TriangleAlert className="mt-0.5 h-4 w-4 shrink-0" />
          {tx('Bài có thể lạc đề: nội dung chưa trả lời câu hỏi của đề.')}
        </p>
      )}

      {item.provider !== 'gemini' && (
        <p className="flex items-start gap-2 rounded-xl bg-slate-50 px-3.5 py-2.5 text-xs text-slate-500">
          <Badge tone={provider.tone}>{provider.label}</Badge>
          <span className="pt-0.5">
            {task2
              ? tx('Chỉ ước lượng TR, CC, LR trong khoảng band 4 đến 6 dựa trên số từ, số đoạn, từ nối, từ khóa của đề và từ lặp; không chấm ngữ pháp.')
              : tx('Chưa chấm ngữ pháp, chỉ bắt một vài lỗi chắc chắn. Khi dịch vụ AI hoạt động, bài được chấm đầy đủ.')}
          </span>
        </p>
      )}

      {a.overview && <p className="text-sm text-slate-700">{a.overview}</p>}
      {task2 && <CriteriaNotes analysis={a} />}

      {a.strengths && (
        <div className="flex items-start gap-3 rounded-xl border border-emerald-200 bg-emerald-50/70 px-4 py-3 text-sm text-emerald-900">
          <CircleCheck className="mt-0.5 h-5 w-5 shrink-0 text-emerald-600" />
          <div>
            <div className="font-semibold">{tx('Điểm mạnh')}</div>
            <div className="mt-0.5 text-emerald-800">{a.strengths}</div>
          </div>
        </div>
      )}

      {a.errors.length > 0 && (
        <div>
          <div className="mb-2 text-sm font-semibold text-slate-900">{tx('Lỗi cần sửa (')}{a.errors.length})</div>
          <ul className="space-y-2">
            {a.errors.map((e, i) => (
              <li key={i} className="rounded-xl border border-slate-200 bg-slate-50/60 px-3.5 py-3 text-sm">
                <div className="flex flex-wrap items-center gap-x-2 gap-y-1">
                  <span className="rounded-md bg-rose-50 px-1.5 py-0.5 font-medium text-rose-700 line-through decoration-rose-300">
                    {e.original}
                  </span>
                  <ArrowRight className="h-4 w-4 text-slate-400" />
                  <span className="rounded-md bg-emerald-50 px-1.5 py-0.5 font-semibold text-emerald-700">{e.corrected}</span>
                </div>
                {e.explanation && <div className="mt-1.5 text-slate-500">{e.explanation}</div>}
              </li>
            ))}
          </ul>
        </div>
      )}

      {a.tips.length > 0 && (
        <div className="flex items-start gap-3 rounded-xl border border-amber-200 bg-amber-50/70 px-4 py-3 text-sm text-amber-900">
          <Lightbulb className="mt-0.5 h-5 w-5 shrink-0 text-amber-600" />
          <div>
            <div className="font-semibold">{tx('Gợi ý cải thiện')}</div>
            <ul className="mt-1 list-disc space-y-1 pl-5 text-amber-800">
              {a.tips.map((t, i) => (
                <li key={i}>{t}</li>
              ))}
            </ul>
          </div>
        </div>
      )}
    </div>
  )
}

function GradingSkeleton() {
  return (
    <div className="space-y-4" aria-busy="true" aria-label={tx('Đang chấm bài')}>
      <div className="flex flex-wrap items-center gap-6">
        <div className="skeleton h-20 w-20 !rounded-full" />
        <div className="grid min-w-[16rem] flex-1 gap-3 sm:grid-cols-2">
          <div className="skeleton h-8" />
          <div className="skeleton h-8" />
          <div className="skeleton h-8" />
          <div className="skeleton h-8" />
        </div>
      </div>
      <div className="skeleton h-16" />
      <div className="skeleton h-24" />
    </div>
  )
}

// Đo chiều rộng khung chứa để vẽ biểu đồ đúng cỡ chữ ở mọi màn hình
function useWidth() {
  const ref = useRef(null)
  const [width, setWidth] = useState(0)
  useEffect(() => {
    const el = ref.current
    if (!el) return
    const update = () => setWidth(el.clientWidth)
    update()
    const observer = new ResizeObserver(update)
    observer.observe(el)
    return () => observer.disconnect()
  }, [])
  return [ref, width]
}

// Biểu đồ đường band tổng theo thời gian (SVG thuần, không cần thư viện). Trục từ 3 đến 9.
const CHART_MIN = 3
const CHART_MAX = 9

function ProgressChart({ points }) {
  const [ref, width] = useWidth()
  const H = 220
  const pad = { l: 34, r: 20, t: 24, b: 32 }
  const W = Math.max(width, 240)
  const n = points.length
  const inner = W - pad.l - pad.r
  const x = (i) => pad.l + (n === 1 ? inner / 2 : (i * inner) / (n - 1))
  const y = (v) => pad.t + (1 - (v - CHART_MIN) / (CHART_MAX - CHART_MIN)) * (H - pad.t - pad.b)
  const line = points.map((p, i) => `${i ? 'L' : 'M'}${x(i).toFixed(1)} ${y(p.overall).toFixed(1)}`).join(' ')
  const area = `${line} L${x(n - 1).toFixed(1)} ${y(CHART_MIN)} L${x(0).toFixed(1)} ${y(CHART_MIN)} Z`
  const last = points[n - 1]
  return (
    <div ref={ref}>
      {width > 0 && (
        <svg width={W} height={H} role="img" aria-label={tx('Biểu đồ band tổng theo thời gian')}>
          <defs>
            <linearGradient id="coach-area" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" style={{ stopColor: 'rgb(var(--brand-500))', stopOpacity: 0.22 }} />
              <stop offset="100%" style={{ stopColor: 'rgb(var(--brand-500))', stopOpacity: 0 }} />
            </linearGradient>
          </defs>
          {[3, 4, 5, 6, 7, 8, 9].map((v) => (
            <g key={v}>
              <line
                x1={pad.l}
                x2={W - pad.r}
                y1={y(v)}
                y2={y(v)}
                strokeDasharray={v === CHART_MIN ? undefined : '3 4'}
                style={{ stroke: 'rgb(var(--neutral-200))' }}
              />
              <text x={pad.l - 8} y={y(v) + 4} textAnchor="end" fontSize="11" style={{ fill: 'rgb(var(--neutral-500))' }}>
                {v}
              </text>
            </g>
          ))}
          <path d={area} fill="url(#coach-area)" />
          <path
            d={line}
            fill="none"
            strokeWidth="2.5"
            strokeLinejoin="round"
            strokeLinecap="round"
            style={{ stroke: 'rgb(var(--brand-400))' }}
          />
          {points.map((p, i) => (
            <circle
              key={p.id}
              cx={x(i)}
              cy={y(p.overall)}
              r={i === n - 1 ? 6 : 4.5}
              stroke="#fff"
              strokeWidth="2"
              style={{ fill: p.provider === 'gemini' ? 'rgb(var(--brand-600))' : 'rgb(var(--neutral-400))' }}
            >
              <title>{`${fmtDateTime(p.created_at)}: band ${fmtBand(p.overall)} (${(PROVIDER[p.provider] || PROVIDER.rules).label})`}</title>
            </circle>
          ))}
          <text
            x={x(n - 1)}
            y={y(last.overall) - 14}
            textAnchor="middle"
            fontSize="12"
            fontWeight="700"
            style={{ fill: 'rgb(var(--brand-900))' }}
          >
            {fmtBand(last.overall)}
          </text>
          <text x={x(0)} y={H - 8} textAnchor={n === 1 ? 'middle' : 'start'} fontSize="11" style={{ fill: 'rgb(var(--neutral-500))' }}>
            {shortDate(points[0].created_at)}
          </text>
          {n > 1 && (
            <text x={x(n - 1)} y={H - 8} textAnchor="end" fontSize="11" style={{ fill: 'rgb(var(--neutral-500))' }}>
              {shortDate(last.created_at)}
            </text>
          )}
        </svg>
      )}
      <div className="mt-1 flex flex-wrap gap-x-5 gap-y-1 text-xs text-slate-500">
        <span className="flex items-center gap-1.5">
          <span className="h-2.5 w-2.5 rounded-full bg-brand-600" />{tx(' AI chấm')}</span>
        <span className="flex items-center gap-1.5">
          <span className="h-2.5 w-2.5 rounded-full bg-slate-400" />{tx(' Ước lượng theo luật (không so sánh trực tiếp với điểm AI chấm)')}</span>
      </div>
    </div>
  )
}

const SectionSkeleton = () => <div className="skeleton h-40" aria-busy="true" aria-label={tx('Đang tải')} />

export default function Coach() {
  const toast = useToast()
  const [promptId, setPromptId] = useState('')
  const [text, setText] = useState('')
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const resultRef = useRef(null)
  const prompts = useAsync(() => api.get('/coach/prompts'), [])
  const history = useAsync(() => api.get('/coach/history?limit=10'), [])
  const progress = useAsync(() => api.get('/coach/progress?limit=30'), [])

  useEffect(() => {
    if (result) resultRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }, [result])

  const list = prompts.data?.prompts || []
  const prompt = list.find((p) => p.id === promptId) || list[0]
  const minWords = prompts.data?.min_words || 250
  const chars = text.trim().length
  const words = chars ? text.trim().split(/\s+/).length : 0
  const tooShort = chars < MIN_CHARS

  const submit = async (e) => {
    e.preventDefault()
    setBusy(true)
    setError('')
    try {
      setResult(await api.post('/coach/feedback', { prompt_id: prompt.id, text }))
      toast.success(tx('Đã chấm xong bài của bạn.'))
      history.reload()
      progress.reload()
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  const points = progress.data?.points || []
  const items = history.data || []

  return (
    <>
      <Hero
        compact
        docTitle="AI Coach"
        eyebrow="IELTS Writing Task 2"
        title="AI Coach"
        subtitle={tx('Chọn đề, viết bài và nhận band theo 4 tiêu chí kèm lỗi cần sửa.')}
        lead={
          <div className="flex h-14 w-14 shrink-0 items-center justify-center rounded-2xl bg-gradient-to-br from-brand-500 to-accent-500 text-white shadow-lg shadow-brand-500/30">
            <Sparkles className="h-7 w-7" />
          </div>
        }
        chips={[
          [Target, tx('Trả lời đề')],
          [Link2, tx('Mạch lạc')],
          [BookOpen, tx('Vốn từ')],
          [SpellCheck, tx('Ngữ pháp')],
        ]}
      />

      <form onSubmit={submit} className="card space-y-4">
        <ErrorBox message={prompts.error} />
        <div className="flex flex-wrap items-center justify-between gap-3">
          <Segmented
            label={tx('Chọn đề')}
            value={prompt?.id}
            onChange={setPromptId}
            options={list.map((p, i) => ({ value: p.id, label: tx('Đề {0}', [i + 1]), icon: PenLine }))}
          />
          {prompt?.sample && (
            <button
              type="button"
              className="inline-flex items-center gap-1.5 rounded-lg px-2 py-1 text-sm font-semibold text-brand-700 transition hover:bg-brand-50 hover:text-brand-800 disabled:opacity-50"
              onClick={() => setText(prompt.sample)}
              disabled={busy}
            >
              <WandSparkles className="h-4 w-4" />{tx('Dùng bài mẫu để thử')}</button>
          )}
        </div>

        {prompts.loading && <div className="skeleton h-32" />}
        {prompt && (
          <div className="rounded-xl border border-slate-200 bg-slate-50/70 px-4 py-3">
            <div className="text-sm font-semibold text-slate-900">{prompt.title}</div>
            <p className="mt-1 whitespace-pre-line text-sm leading-relaxed text-slate-700">{prompt.question}</p>
          </div>
        )}

        <div>
          <label htmlFor="coach-text" className="mb-1.5 block text-sm font-medium text-slate-700">
            {tx('Bài viết của bạn')}
          </label>
          <textarea
            id="coach-text"
            className="input min-h-72"
            value={text}
            onChange={(e) => setText(e.target.value)}
            minLength={MIN_CHARS}
            maxLength={MAX_CHARS}
            placeholder={tx('Viết hoặc dán bài tiếng Anh của bạn vào đây…')}
            disabled={busy}
            required
          />
          <div className="mt-1.5 flex flex-wrap items-center justify-between gap-2 text-xs">
            <span className="tabular-nums text-slate-500">
              {words}/{minWords}{tx(' từ · ')}{text.length}/{MAX_CHARS}{tx(' ký tự')}</span>
            <span className={words < minWords ? 'text-amber-700' : 'text-emerald-700'}>
              {tooShort
                ? tx('Cần thêm {0} ký tự nữa', [MIN_CHARS - chars])
                : words < minWords
                  ? tx('Dưới {0} từ sẽ bị trừ ở tiêu chí trả lời đề', [minWords])
                  : tx('Đủ độ dài yêu cầu')}
            </span>
          </div>
        </div>

        <p className="flex items-start gap-2 rounded-xl bg-slate-50 px-3.5 py-2.5 text-xs text-slate-500">
          <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0" />{tx('Nếu hệ thống bật chấm bằng AI, bài của bạn sẽ được gửi tới Google để chấm. Đừng dán thông tin cá nhân (họ tên, số điện thoại, địa chỉ) vào bài.')}</p>
        <ErrorBox message={error} />
        <div className="flex flex-wrap items-center justify-between gap-2">
          <AiStatusBadge refresh={result?.id ?? 0} />
          <button className="btn-primary" disabled={busy || tooShort || !prompt}>
            {busy ? <Spinner /> : <Sparkles className="h-4 w-4" />}
            {busy ? tx('Đang chấm…') : tx('Chấm bài')}
          </button>
        </div>
      </form>

      {(busy || result) && (
        <div ref={resultRef} className="card mt-5 scroll-mt-20 animate-pop-in">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
            <h2 className="font-semibold text-slate-900">{tx('Kết quả chấm bài')}</h2>
            {!busy && result && (
              <div className="flex items-center gap-2">
                <Badge tone={(PROVIDER[result.provider] || PROVIDER.rules).tone}>
                  {(PROVIDER[result.provider] || PROVIDER.rules).label}
                </Badge>
                <span className="text-xs text-slate-500">{fmtDateTime(result.created_at)}</span>
              </div>
            )}
          </div>
          {busy ? <GradingSkeleton /> : <Result item={result} />}
        </div>
      )}

      <section className="mt-8">
        <h2 className="mb-3 text-base font-semibold text-slate-900">{tx('Tiến bộ của bạn')}</h2>
        {progress.loading ? (
          <SectionSkeleton />
        ) : progress.error ? (
          <ErrorBox message={progress.error} />
        ) : points.length === 0 ? (
          <EmptyState icon={TrendingUp} title={tx('Chưa có lượt chấm nào có điểm')}>{tx('Hãy nộp bài đầu tiên để bắt đầu theo dõi tiến bộ.')}</EmptyState>
        ) : (
          <div className="space-y-4">
            <div className="grid gap-4 sm:grid-cols-3">
              <StatCard icon={MessageSquareText} tone="brand" label={tx('Số lượt chấm')} value={points.length} />
              <StatCard icon={TrendingUp} tone="sky" label={tx('Band trung bình')} value={fmtBand(progress.data.average)} hint={tx('Thang band 9')} />
              <StatCard icon={Trophy} tone="amber" label={tx('Band cao nhất')} value={fmtBand(progress.data.best)} hint={tx('Thang band 9')} />
            </div>
            <div className="card">
              {points.length < 2 ? (
                <p className="text-sm text-slate-500">{tx('Cần ít nhất 2 lượt chấm để vẽ biểu đồ.')}</p>
              ) : (
                <ProgressChart points={points} />
              )}
            </div>
          </div>
        )}
      </section>

      <section className="mt-8">
        <h2 className="mb-3 text-base font-semibold text-slate-900">{tx('Lịch sử gần đây')}</h2>
        {history.loading ? (
          <div className="space-y-2">
            <div className="skeleton h-14" />
            <div className="skeleton h-14" />
          </div>
        ) : history.error ? (
          <ErrorBox message={history.error} />
        ) : items.length === 0 ? (
          <EmptyState icon={MessageSquareText} title={tx('Chưa có lượt chấm nào')}>{tx('Các bài bạn đã nộp sẽ hiện ở đây để xem lại.')}</EmptyState>
        ) : (
          <div className="space-y-2">
            {items.map((h) => {
              const provider = PROVIDER[h.provider] || PROVIDER.rules
              const task2 = isTask2(h.analysis)
              return (
                <details key={h.id} className="group card overflow-hidden !p-0">
                  <summary className="flex cursor-pointer list-none items-center gap-3 px-4 py-3 transition hover:bg-slate-50 [&::-webkit-details-marker]:hidden">
                    <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-brand-50 text-brand-700">
                      {h.kind === 'speaking' ? <Mic className="h-[18px] w-[18px]" /> : <PenLine className="h-[18px] w-[18px]" />}
                    </span>
                    <span className="min-w-0 flex-1">
                      <span className="block truncate text-sm font-semibold text-slate-900">
                        {task2 ? h.analysis.prompt_title : h.kind === 'speaking' ? tx('Bài nói') : tx('Bài viết')}
                      </span>
                      <span className="block text-xs text-slate-500">{fmtDateTime(h.created_at)}</span>
                    </span>
                    <span className="hidden sm:block">
                      <Badge tone={provider.tone}>{provider.label}</Badge>
                    </span>
                    {h.overall !== null && h.overall !== undefined && <ScoreChip value={h.overall} max={task2 ? 9 : 10} />}
                    <ChevronRight className="h-4 w-4 shrink-0 text-slate-400 transition-transform group-open:rotate-90" />
                  </summary>
                  <div className="border-t border-slate-100 px-4 py-4">
                    <Result item={h} />
                  </div>
                </details>
              )
            })}
          </div>
        )}
      </section>
    </>
  )
}
