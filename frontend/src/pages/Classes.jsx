import { useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { ArrowRight, Clock, Plus, School, UserRound, X } from 'lucide-react'
import { api } from '../api'
import { useAuth } from '../auth'
import { useToast } from '../components/feedback'
import {
  Badge,
  ClassMark,
  EmptyState,
  ErrorBox,
  Field,
  Loading,
  PageTitle,
  SearchBox,
  Spinner,
  fold,
  useAsync,
} from '../components/ui'
import { tx } from '../i18n'

const EMPTY = { code: '', name: '', schedule: '', teacher_id: '' }

function CreateClass({ teachers, onCreated, onCancel }) {
  const toast = useToast()
  const [form, setForm] = useState(EMPTY)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value })

  const submit = async (e) => {
    e.preventDefault()
    setError('')
    setBusy(true)
    try {
      await api.post('/classes', {
        code: form.code.trim(),
        name: form.name.trim(),
        schedule: form.schedule.trim() || null,
        teacher_id: form.teacher_id ? Number(form.teacher_id) : null,
      })
      toast.success(tx('Đã tạo lớp {0}.', [form.name.trim()]))
      onCreated()
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <form onSubmit={submit} className="card mb-6 animate-pop-in space-y-4">
      <div className="flex items-center justify-between">
        <h2 className="font-semibold text-slate-900">{tx('Tạo lớp mới')}</h2>
        <button
          type="button"
          onClick={onCancel}
          aria-label={tx('Đóng biểu mẫu')}
          className="rounded-md p-1 text-slate-400 transition hover:bg-slate-100 hover:text-slate-600"
        >
          <X className="h-4 w-4" />
        </button>
      </div>
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <Field label={tx('Mã lớp')}>
          <input className="input" value={form.code} onChange={set('code')} placeholder="IELTS-C1" required autoFocus />
        </Field>
        <Field label={tx('Tên lớp')}>
          <input className="input" value={form.name} onChange={set('name')} required />
        </Field>
        <Field label={tx('Lịch học')}>
          <input className="input" value={form.schedule} onChange={set('schedule')} placeholder="T2-T4 18:00" />
        </Field>
        <Field label={tx('Giáo viên')}>
          <select className="input" value={form.teacher_id} onChange={set('teacher_id')}>
            <option value="">{tx('— Chưa gán —')}</option>
            {teachers.map((t) => (
              <option key={t.id} value={t.id}>
                {t.full_name}
              </option>
            ))}
          </select>
        </Field>
      </div>
      <ErrorBox message={error} />
      <div className="flex justify-end gap-2">
        <button type="button" className="btn-ghost" onClick={onCancel}>{tx('Hủy')}</button>
        <button className="btn-primary" disabled={busy}>
          {busy ? <Spinner /> : <Plus className="h-4 w-4" />}
          {busy ? tx('Đang tạo…') : tx('Tạo lớp')}
        </button>
      </div>
    </form>
  )
}

export default function Classes() {
  const { user } = useAuth()
  const isAdmin = user.role === 'admin'
  const [q, setQ] = useState('')
  const [showForm, setShowForm] = useState(false)
  const { data, error, loading, reload } = useAsync(async () => {
    const [classes, teachers] = await Promise.all([
      api.getAll('/classes'),
      isAdmin ? api.getAll('/users?role=teacher') : Promise.resolve([]),
    ])
    // Số học viên của từng lớp để gắn nhãn (lớp trống vẫn hiện rõ "Chưa có học viên")
    const counts = await Promise.all(
      classes.map((c) =>
        api
          .get(`/reports/class/${c.id}/summary`)
          .then((r) => [c.id, r.student_count])
          .catch(() => [c.id, null]),
      ),
    )
    return { classes, teachers, studentCount: new Map(counts) }
  }, [isAdmin])

  const teacherName = useMemo(() => new Map((data?.teachers || []).map((t) => [t.id, t.full_name])), [data])
  const visible = useMemo(() => {
    const needle = fold(q.trim())
    return (data?.classes || []).filter(
      (c) => !needle || fold(`${c.code} ${c.name} ${teacherName.get(c.teacher_id) || ''}`).includes(needle),
    )
  }, [data, q, teacherName])

  if (loading) return <Loading />
  if (error) return <ErrorBox message={error} />

  return (
    <>
      <PageTitle
        title={tx('Lớp học')}
        subtitle={tx('{0} lớp · giáo viên phụ trách và lịch học.', [data.classes.length])}
      >
        {isAdmin && (
          <button className="btn-primary" onClick={() => setShowForm((v) => !v)} aria-expanded={showForm}>
            <Plus className="h-4 w-4" />{tx('Tạo lớp')}</button>
        )}
      </PageTitle>

      {isAdmin && showForm && (
        <CreateClass
          teachers={data.teachers}
          onCancel={() => setShowForm(false)}
          onCreated={() => {
            setShowForm(false)
            reload()
          }}
        />
      )}

      {data.classes.length > 3 && (
        <SearchBox className="mb-4 w-full sm:w-72" value={q} onChange={setQ} placeholder={tx('Tìm theo mã, tên lớp…')} />
      )}

      {visible.length === 0 ? (
        <EmptyState icon={School} title={data.classes.length === 0 ? tx('Chưa có lớp nào') : tx('Không tìm thấy lớp phù hợp')}>
          {data.classes.length === 0
            ? isAdmin
              ? tx('Bấm "Tạo lớp" để thêm lớp đầu tiên.')
              : tx('Bạn chưa được phân công lớp nào.')
            : tx('Thử đổi từ khóa tìm kiếm.')}
        </EmptyState>
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {visible.map((c) => (
            <Link
              key={c.id}
              to={`/classes/${c.id}`}
              className="card group flex flex-col gap-4 transition hover:-translate-y-0.5 hover:border-brand-300 hover:shadow-md"
            >
              <div className="flex items-start gap-4">
                <ClassMark code={c.code} large />
                <div className="min-w-0 flex-1">
                  <div className="truncate font-semibold text-slate-900 group-hover:text-brand-800">{c.name}</div>
                  <div className="mt-1 flex flex-wrap items-center gap-2">
                    <span className="inline-block rounded-lg bg-brand-50 px-2 py-0.5 text-xs font-bold text-brand-700">
                      {c.code}
                    </span>
                    {data.studentCount.get(c.id) != null && (
                      <Badge tone={data.studentCount.get(c.id) === 0 ? 'amber' : 'green'}>
                        {data.studentCount.get(c.id) === 0 ? tx('Chưa có học viên') : tx('{0} học viên', [data.studentCount.get(c.id)])}
                      </Badge>
                    )}
                  </div>
                </div>
              </div>
              <div className="space-y-1.5 text-sm text-slate-600">
                <div className="flex items-center gap-2">
                  <Clock className="h-4 w-4 shrink-0 text-slate-400" />
                  {c.schedule || tx('Chưa có lịch')}
                </div>
                {isAdmin && (
                  <div className="flex items-center gap-2">
                    <UserRound className="h-4 w-4 shrink-0 text-slate-400" />
                    {teacherName.get(c.teacher_id) || tx('Chưa phân công')}
                  </div>
                )}
              </div>
              <div className="mt-auto flex items-center justify-end gap-1 text-sm font-semibold text-brand-700">{tx('Mở lớp')}<ArrowRight className="h-4 w-4 transition group-hover:translate-x-0.5" />
              </div>
            </Link>
          ))}
        </div>
      )}
    </>
  )
}
