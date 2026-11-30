import { useMemo, useState } from 'react'
import { CalendarClock, CircleCheck, Download, Landmark, Pencil, Plus, Save, Tags, Trash2, TriangleAlert, Wallet, X } from 'lucide-react'
import { api, download } from '../api'
import { useAuth } from '../auth'
import { useConfirm, useToast } from '../components/feedback'
import BankReconcile from '../components/BankReconcile'
import PriceSettings from '../components/PriceSettings'
import StudentPicker, { useStudentChoice } from '../components/StudentPicker'
import {
  Avatar,
  Badge,
  EmptyState,
  ErrorBox,
  Field,
  Loading,
  PageTitle,
  ProgressBar,
  SearchBox,
  Segmented,
  Spinner,
  StatCard,
  TUITION,
  daysFromToday,
  fmtDate,
  fold,
  money,
  percent,
  useAsync,
} from '../components/ui'

const EMPTY_FORM = { student_id: '', class_id: '', promo_code: '', due_date: '', note: '' }

// Dòng nhỏ dưới số tiền khi có khuyến mãi: giá gốc và phần trăm giảm
const DiscountHint = ({ row }) =>
  row.discount_percent > 0 ? (
    <div className="text-xs font-normal text-slate-500">
      Giá gốc {money(row.base_amount)} · giảm {row.discount_percent}% ({row.promo_code})
    </div>
  ) : null

// Khoản quá hạn lên đầu, rồi chưa đóng (hạn gần nhất trước), cuối cùng là đã đóng (mới nhất trước)
const RANK = { overdue: 0, unpaid: 1, paid: 2 }
const byUrgency = (a, b) =>
  RANK[a.status] - RANK[b.status] ||
  (a.status === 'paid' ? b.due_date.localeCompare(a.due_date) : a.due_date.localeCompare(b.due_date))

// Gợi ý ngắn dưới hạn đóng: còn bao nhiêu ngày, trễ bao nhiêu ngày, hoặc ngày đã đóng
function DueHint({ row }) {
  if (row.status === 'paid') {
    return row.paid_at ? <span className="text-xs text-slate-500">Đóng ngày {fmtDate(row.paid_at)}</span> : null
  }
  const days = daysFromToday(row.due_date)
  if (days < 0) return <span className="text-xs font-medium text-rose-600">Trễ {-days} ngày</span>
  if (days === 0) return <span className="text-xs font-medium text-amber-700">Đến hạn hôm nay</span>
  return (
    <span className={`text-xs ${days <= 7 ? 'font-medium text-amber-700' : 'text-slate-500'}`}>Còn {days} ngày</span>
  )
}

const StatusBadge = ({ status }) => <Badge tone={TUITION[status].tone}>{TUITION[status].label}</Badge>

const NameCell = ({ name }) => (
  <div className="flex items-center gap-3">
    <Avatar name={name} size="sm" />
    <span className="whitespace-nowrap font-medium text-slate-900">{name}</span>
  </div>
)

// Nút thao tác của admin trên một khoản chưa đóng: ghi nhận đã đóng, sửa, xóa
function RowActions({ row, onPay, onEdit, onDelete, busyId, wide = false }) {
  if (row.status === 'paid') return null
  const busy = busyId === row.id
  const size = wide ? '' : 'btn-sm'
  return (
    <div className={`flex items-center gap-2 ${wide ? 'mt-3' : 'justify-end'}`}>
      <button className={`btn-ghost ${wide ? 'flex-1' : 'btn-sm'}`} disabled={busy} onClick={() => onPay(row)}>
        {busy ? <Spinner /> : <CircleCheck className="h-4 w-4" />}
        Ghi nhận đã đóng
      </button>
      <button
        className={`btn-ghost ${size}`}
        disabled={busy}
        onClick={() => onEdit(row)}
        aria-label="Sửa khoản học phí"
        title="Sửa khoản học phí"
      >
        <Pencil className="h-4 w-4" />
      </button>
      <button
        className={`btn-ghost text-rose-700 hover:border-rose-200 hover:bg-rose-50 ${size}`}
        disabled={busy}
        onClick={() => onDelete(row)}
        aria-label="Xóa khoản học phí"
        title="Xóa khoản học phí"
      >
        <Trash2 className="h-4 w-4" />
      </button>
    </div>
  )
}

// Bảng trên máy tính, danh sách thẻ trên điện thoại
function TuitionList({ rows, nameOf, onPay, onEdit, onDelete, busyId, emptyHint }) {
  if (rows.length === 0) {
    return (
      <EmptyState icon={Wallet} title="Không có khoản học phí nào">
        {emptyHint}
      </EmptyState>
    )
  }
  return (
    <>
      <ul className="space-y-3 md:hidden">
        {rows.map((t) => (
          <li key={t.id} className="card !p-4">
            <div className="flex items-start justify-between gap-3">
              <div className="min-w-0">
                {nameOf && (
                  <div className="mb-2">
                    <NameCell name={nameOf(t.student_id)} />
                  </div>
                )}
                <div className="text-xl font-bold tabular-nums tracking-tight text-slate-900">{money(t.amount)}</div>
                <DiscountHint row={t} />
              </div>
              <StatusBadge status={t.status} />
            </div>
            <div className="mt-2 flex flex-wrap items-baseline gap-x-2 text-sm text-slate-600">
              <span>
                Hạn đóng: <b className="text-slate-900">{fmtDate(t.due_date)}</b>
              </span>
              <DueHint row={t} />
            </div>
            {t.note && <p className="mt-1 text-sm text-slate-500">{t.note}</p>}
            {t.status !== 'paid' && <p className="mt-1 text-sm text-slate-500">Nội dung chuyển khoản: <b>{t.transfer_code}</b></p>}
            {onPay && <RowActions row={t} onPay={onPay} onEdit={onEdit} onDelete={onDelete} busyId={busyId} wide />}
          </li>
        ))}
      </ul>

      <div className="card hidden overflow-x-auto !p-0 md:block">
        <table className="w-full">
          <thead className="border-b border-slate-200">
            <tr>
              {nameOf && <th className="th">Học viên</th>}
              <th className="th text-right">Số tiền</th>
              <th className="th">Hạn đóng</th>
              <th className="th">Trạng thái</th>
              <th className="th">Ghi chú</th>
              {onPay && <th className="th" />}
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {rows.map((t) => (
              <tr key={t.id}>
                {nameOf && (
                  <td className="td">
                    <NameCell name={nameOf(t.student_id)} />
                  </td>
                )}
                <td className="td text-right font-semibold tabular-nums text-slate-900">
                  {money(t.amount)}
                  <DiscountHint row={t} />
                </td>
                <td className="td">
                  <div>{fmtDate(t.due_date)}</div>
                  <DueHint row={t} />
                </td>
                <td className="td">
                  <StatusBadge status={t.status} />
                </td>
                <td className="td text-slate-500">
                  {t.note || '—'}
                  {t.status !== 'paid' && <div className="whitespace-nowrap text-xs">Mã CK: <b>{t.transfer_code}</b></div>}
                </td>
                {onPay && (
                  <td className="td text-right">
                    <RowActions row={t} onPay={onPay} onEdit={onEdit} onDelete={onDelete} busyId={busyId} />
                  </td>
                )}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  )
}

// Ô chọn mã khuyến mãi đang áp dụng
const PromoSelect = ({ promos, value, onChange, disabled }) => (
  <select className="input" value={value} onChange={onChange} disabled={disabled}>
    <option value="">— Không áp dụng —</option>
    {promos
      .filter((p) => p.is_active || p.code === value)
      .map((p) => (
        <option key={p.id} value={p.code}>
          {p.code} (giảm {p.percent}%)
        </option>
      ))}
  </select>
)

// Số tiền máy chủ tính theo bảng giá của lớp đã chọn
function Quote({ classId, promoCode }) {
  const { data, error } = useAsync(
    () =>
      classId
        ? api.get(`/tuition/quote?class_id=${classId}${promoCode ? `&promo_code=${promoCode}` : ''}`)
        : Promise.resolve(null),
    [classId, promoCode],
  )
  if (!classId) return <p className="text-sm text-slate-500">Chọn lớp để xem học phí theo bảng giá.</p>
  if (error) return <ErrorBox message={error} />
  if (!data) return <p className="text-sm text-slate-500">Đang tính…</p>
  return (
    <p className="rounded-xl bg-slate-50 px-3.5 py-2.5 text-sm text-slate-700">
      {money(data.unit_price)} × {data.sessions} buổi + học liệu {money(data.materials_fee)} = {money(data.base_amount)}
      {data.discount_percent > 0 && ` − ${data.discount_percent}% (${money(data.discount_amount)})`}
      {' → phải đóng '}
      <b className="tabular-nums text-slate-900">{money(data.amount)}</b>
    </p>
  )
}

function CreateTuition({ students, classes, promos, onCreated, onCancel }) {
  const toast = useToast()
  const [form, setForm] = useState(EMPTY_FORM)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value })

  const submit = async (e) => {
    e.preventDefault()
    setError('')
    setBusy(true)
    try {
      await api.post('/tuition', {
        student_id: Number(form.student_id),
        class_id: Number(form.class_id),
        promo_code: form.promo_code || null,
        due_date: form.due_date,
        note: form.note.trim() || null,
      })
      toast.success('Đã tạo khoản học phí.')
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
        <h2 className="font-semibold text-slate-900">Tạo khoản học phí</h2>
        <button
          type="button"
          onClick={onCancel}
          aria-label="Đóng biểu mẫu"
          className="rounded-md p-1 text-slate-400 transition hover:bg-slate-100 hover:text-slate-600"
        >
          <X className="h-4 w-4" />
        </button>
      </div>
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
        <Field label="Học viên">
          <select className="input" value={form.student_id} onChange={set('student_id')} required autoFocus>
            <option value="">— Chọn —</option>
            {students.map((s) => (
              <option key={s.id} value={s.id}>
                {s.full_name}
              </option>
            ))}
          </select>
        </Field>
        <Field label="Lớp">
          <select className="input" value={form.class_id} onChange={set('class_id')} required>
            <option value="">— Chọn —</option>
            {classes.map((c) => (
              <option key={c.id} value={c.id}>
                {c.code}
              </option>
            ))}
          </select>
        </Field>
        <Field label="Mã khuyến mãi">
          <PromoSelect promos={promos} value={form.promo_code} onChange={set('promo_code')} />
        </Field>
        <Field label="Hạn đóng">
          <input className="input" type="date" value={form.due_date} onChange={set('due_date')} required />
        </Field>
        <Field label="Ghi chú">
          <input className="input" value={form.note} onChange={set('note')} placeholder="Ví dụ: Học phí khóa 11" />
        </Field>
      </div>
      <Quote classId={form.class_id} promoCode={form.promo_code} />
      <ErrorBox message={error} />
      <div className="flex justify-end gap-2">
        <button type="button" className="btn-ghost" onClick={onCancel}>
          Hủy
        </button>
        <button className="btn-primary" disabled={busy}>
          {busy ? <Spinner /> : <Plus className="h-4 w-4" />}
          {busy ? 'Đang tạo…' : 'Tạo khoản'}
        </button>
      </div>
    </form>
  )
}

// Sửa khoản chưa đóng: hạn đóng, ghi chú, mã khuyến mãi. Số tiền do máy chủ tính lại, không nhập tay.
function EditTuition({ row, studentName, promos, onSaved, onCancel }) {
  const toast = useToast()
  const [form, setForm] = useState({ due_date: row.due_date, note: row.note || '', promo_code: row.promo_code || '' })
  const canDiscount = row.base_amount !== null
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value })

  const submit = async (e) => {
    e.preventDefault()
    setError('')
    setBusy(true)
    try {
      const changes = { due_date: form.due_date, note: form.note.trim() || null }
      if (canDiscount && form.promo_code !== (row.promo_code || '')) changes.promo_code = form.promo_code || null
      await api.patch(`/tuition/${row.id}`, changes)
      toast.success(`Đã cập nhật khoản học phí của ${studentName}.`)
      onSaved()
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <form onSubmit={submit} className="card mb-6 animate-pop-in space-y-4">
      <div className="flex items-center justify-between">
        <h2 className="font-semibold text-slate-900">Sửa khoản học phí · {studentName}</h2>
        <button
          type="button"
          onClick={onCancel}
          aria-label="Đóng biểu mẫu"
          className="rounded-md p-1 text-slate-400 transition hover:bg-slate-100 hover:text-slate-600"
        >
          <X className="h-4 w-4" />
        </button>
      </div>
      <p className="text-sm text-slate-600">
        Số tiền: <b className="tabular-nums text-slate-900">{money(row.amount)}</b> (tính theo bảng giá, không sửa tay).
      </p>
      <div className="grid gap-3 sm:grid-cols-3">
        <Field label="Mã khuyến mãi" hint={canDiscount ? undefined : 'Khoản cũ chưa có giá gốc'}>
          <PromoSelect promos={promos} value={form.promo_code} onChange={set('promo_code')} disabled={!canDiscount} />
        </Field>
        <Field label="Hạn đóng">
          <input className="input" type="date" value={form.due_date} onChange={set('due_date')} required />
        </Field>
        <Field label="Ghi chú">
          <input className="input" value={form.note} onChange={set('note')} />
        </Field>
      </div>
      <ErrorBox message={error} />
      <div className="flex justify-end gap-2">
        <button type="button" className="btn-ghost" onClick={onCancel}>
          Hủy
        </button>
        <button className="btn-primary" disabled={busy}>
          {busy ? <Spinner /> : <Save className="h-4 w-4" />}
          {busy ? 'Đang lưu…' : 'Lưu thay đổi'}
        </button>
      </div>
    </form>
  )
}

function AdminTuition() {
  const toast = useToast()
  const confirm = useConfirm()
  const [status, setStatus] = useState('')
  const [q, setQ] = useState('')
  const [showForm, setShowForm] = useState(false)
  const [showPrices, setShowPrices] = useState(false)
  const [showBank, setShowBank] = useState(false)
  const [busy, setBusy] = useState('') // 'overdue' | 'export' khi đang chạy
  const [busyId, setBusyId] = useState(null) // khoản đang ghi nhận đóng hoặc đang xóa
  const [editing, setEditing] = useState(null) // khoản đang sửa
  const { data, error, loading, reload } = useAsync(async () => {
    const [rows, students, summary, classes, promos] = await Promise.all([
      api.getAll('/tuition'),
      api.getAll('/students'),
      api.get('/tuition/summary'),
      api.getAll('/classes'),
      api.get('/tuition/promos'),
    ])
    return { rows, students, summary, classes, promos }
  }, [])

  const nameMap = useMemo(() => new Map((data?.students || []).map((s) => [s.id, s.full_name])), [data])
  const nameOf = (id) => nameMap.get(id) || `#${id}`
  const rows = data?.rows
  // Lọc ngay trên trình duyệt: đổi trạng thái hay gõ tên không phải tải lại trang
  const visible = useMemo(() => {
    const needle = fold(q.trim())
    return (rows || [])
      .filter((t) => (!status || t.status === status) && (!needle || fold(nameMap.get(t.student_id)).includes(needle)))
      .sort(byUrgency)
  }, [rows, status, q, nameMap])

  const markOverdue = async () => {
    const ok = await confirm({
      title: 'Đánh dấu các khoản quá hạn?',
      message: 'Mọi khoản chưa đóng đã qua hạn đóng sẽ chuyển sang trạng thái Quá hạn.',
      confirmLabel: 'Đánh dấu',
    })
    if (!ok) return
    setBusy('overdue')
    try {
      const r = await api.post('/tuition/mark-overdue')
      toast.success(r.updated ? `Đã đánh dấu quá hạn ${r.updated} khoản.` : 'Không có khoản nào cần đánh dấu quá hạn.')
      await reload()
    } catch (err) {
      toast.error(err.message)
    } finally {
      setBusy('')
    }
  }

  const exportXlsx = async () => {
    setBusy('export')
    try {
      await download('/reports/tuition/export.xlsx', 'bao-cao-hoc-phi.xlsx')
      toast.success('Đã tải báo cáo học phí.')
    } catch (err) {
      toast.error(err.message)
    } finally {
      setBusy('')
    }
  }

  const pay = async (t) => {
    const ok = await confirm({
      title: 'Ghi nhận đã đóng học phí?',
      message: `Khoản ${money(t.amount)} của ${nameOf(t.student_id)} sẽ được đánh dấu là đã đóng.`,
      confirmLabel: 'Ghi nhận',
    })
    if (!ok) return
    setBusyId(t.id)
    try {
      await api.post(`/tuition/${t.id}/pay`)
      if (editing?.id === t.id) setEditing(null)
      toast.success(`Đã ghi nhận ${nameOf(t.student_id)} đóng ${money(t.amount)}.`)
      await reload()
    } catch (err) {
      toast.error(err.message)
    } finally {
      setBusyId(null)
    }
  }

  const remove = async (t) => {
    const ok = await confirm({
      title: 'Xóa khoản học phí?',
      message: `Khoản ${money(t.amount)} của ${nameOf(t.student_id)} (hạn ${fmtDate(t.due_date)}) sẽ bị xóa. Chỉ xóa được khoản chưa đóng.`,
      confirmLabel: 'Xóa khoản',
      tone: 'danger',
    })
    if (!ok) return
    setBusyId(t.id)
    try {
      await api.del(`/tuition/${t.id}`)
      if (editing?.id === t.id) setEditing(null)
      toast.success(`Đã xóa khoản học phí của ${nameOf(t.student_id)}.`)
      await reload()
    } catch (err) {
      toast.error(err.message)
    } finally {
      setBusyId(null)
    }
  }

  const startEdit = (t) => {
    setShowForm(false)
    setEditing(t)
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  if (loading) return <Loading />
  if (error) return <ErrorBox message={error} />
  const { students, summary, classes, promos } = data
  const counts = summary.count_by_status
  const total = summary.paid + summary.unpaid + summary.overdue
  const rate = total ? summary.paid / total : null
  const shownTotal = visible.reduce((s, t) => s + t.amount, 0)

  return (
    <>
      <PageTitle title="Học phí" subtitle="Các khoản học phí và trạng thái thanh toán.">
        <button className="btn-ghost" onClick={markOverdue} disabled={busy === 'overdue'}>
          {busy === 'overdue' ? <Spinner /> : <CalendarClock className="h-4 w-4" />}
          Đánh dấu quá hạn
        </button>
        <button className="btn-ghost" onClick={() => setShowPrices((v) => !v)} aria-expanded={showPrices}>
          <Tags className="h-4 w-4" />
          Bảng giá
        </button>
        <button className="btn-ghost" onClick={() => setShowBank((v) => !v)} aria-expanded={showBank}>
          <Landmark className="h-4 w-4" />
          Đối soát
        </button>
        <button className="btn-ghost" onClick={exportXlsx} disabled={busy === 'export'}>
          {busy === 'export' ? <Spinner /> : <Download className="h-4 w-4" />}
          Xuất Excel
        </button>
        <button
          className="btn-primary"
          onClick={() => {
            setEditing(null)
            setShowForm((v) => !v)
          }}
          aria-expanded={showForm}
        >
          <Plus className="h-4 w-4" />
          Tạo khoản
        </button>
      </PageTitle>

      <div className="mb-4 grid gap-4 sm:grid-cols-3">
        <StatCard icon={Wallet} tone="amber" label="Chưa đóng" value={money(summary.unpaid)} hint={`${counts.unpaid} khoản`} />
        <StatCard icon={TriangleAlert} tone="rose" label="Quá hạn" value={money(summary.overdue)} hint={`${counts.overdue} khoản`} />
        <StatCard icon={CircleCheck} tone="emerald" label="Đã thu" value={money(summary.paid)} hint={`${counts.paid} khoản`} />
      </div>

      {total > 0 && (
        <div className="card mb-6">
          <div className="mb-2 flex items-baseline justify-between gap-3 text-sm">
            <span className="font-medium text-slate-700">Tỷ lệ đã thu</span>
            <span className="font-semibold tabular-nums text-slate-900">{percent(rate)}</span>
          </div>
          <ProgressBar value={rate} tone="green" label="Tỷ lệ học phí đã thu" />
          <div className="mt-2 text-xs text-slate-500">
            {money(summary.paid)} trên tổng {money(total)}
          </div>
        </div>
      )}

      {showPrices && <PriceSettings onChanged={reload} />}
      {showBank && <BankReconcile rows={data.rows} nameOf={nameOf} onChanged={reload} />}

      {showForm && (
        <CreateTuition
          students={students}
          classes={classes}
          promos={promos}
          onCancel={() => setShowForm(false)}
          onCreated={() => {
            setShowForm(false)
            reload()
          }}
        />
      )}

      {editing && (
        <EditTuition
          key={editing.id}
          row={editing}
          studentName={nameOf(editing.student_id)}
          promos={promos}
          onCancel={() => setEditing(null)}
          onSaved={() => {
            setEditing(null)
            reload()
          }}
        />
      )}

      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <Segmented
          label="Lọc theo trạng thái"
          value={status}
          onChange={setStatus}
          options={[
            { value: '', label: 'Tất cả', count: counts.unpaid + counts.overdue + counts.paid },
            { value: 'overdue', label: 'Quá hạn', count: counts.overdue },
            { value: 'unpaid', label: 'Chưa đóng', count: counts.unpaid },
            { value: 'paid', label: 'Đã đóng', count: counts.paid },
          ]}
        />
        <SearchBox className="w-full sm:w-64" value={q} onChange={setQ} placeholder="Tìm học viên…" />
      </div>

      <TuitionList
        rows={visible}
        nameOf={nameOf}
        onPay={pay}
        onEdit={startEdit}
        onDelete={remove}
        busyId={busyId}
        emptyHint={q || status ? 'Thử đổi bộ lọc hoặc từ khóa tìm kiếm.' : 'Bấm "Tạo khoản" để thêm khoản học phí đầu tiên.'}
      />
      {visible.length > 0 && (
        <p className="mt-3 text-sm text-slate-600">
          Hiển thị {visible.length} khoản · tổng <b className="tabular-nums text-slate-700">{money(shownTotal)}</b>
        </p>
      )}
    </>
  )
}

function FamilyTuition() {
  const { list, studentId, setPicked, loading: pl } = useStudentChoice()
  const { data, error, loading } = useAsync(
    () => (studentId ? api.getAll(`/tuition?student_id=${studentId}`) : Promise.resolve([])),
    [studentId],
  )
  if (pl || loading) return <Loading />
  if (error) return <ErrorBox message={error} />

  const title = (
    <PageTitle title="Học phí" subtitle="Các khoản học phí và trạng thái thanh toán.">
      <StudentPicker list={list} value={studentId} onChange={setPicked} />
    </PageTitle>
  )
  if (!studentId) {
    return (
      <>
        {title}
        <EmptyState icon={Wallet} title="Chưa có học viên nào được liên kết">
          Liên hệ trung tâm để liên kết tài khoản với học viên.
        </EmptyState>
      </>
    )
  }

  const rows = [...data].sort(byUrgency)
  const sum = (test) => rows.filter(test).reduce((s, t) => s + t.amount, 0)
  const owed = sum((t) => t.status !== 'paid')
  const overdue = rows.filter((t) => t.status === 'overdue')
  const next = rows.find((t) => t.status === 'unpaid') // đã sắp theo hạn gần nhất
  const nextDays = next ? daysFromToday(next.due_date) : null

  return (
    <>
      {title}
      {overdue.length > 0 && (
        <div role="alert" className="mb-4 flex items-start gap-3 rounded-2xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">
          <TriangleAlert className="mt-0.5 h-5 w-5 shrink-0" />
          <span>
            Có <b>{overdue.length} khoản quá hạn</b> với tổng <b>{money(sum((t) => t.status === 'overdue'))}</b>. Vui lòng liên hệ
            trung tâm để được hỗ trợ.
          </span>
        </div>
      )}
      <div className="mb-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard
          icon={owed > 0 ? Wallet : CircleCheck}
          tone={owed > 0 ? 'amber' : 'emerald'}
          label="Còn phải đóng"
          value={money(owed)}
          hint={owed > 0 ? `${rows.filter((t) => t.status !== 'paid').length} khoản` : 'Không có khoản nào còn nợ'}
        />
        <StatCard
          icon={TriangleAlert}
          tone={overdue.length > 0 ? 'rose' : 'emerald'}
          label="Quá hạn"
          value={money(sum((t) => t.status === 'overdue'))}
          hint={`${overdue.length} khoản`}
        />
        <StatCard
          icon={CircleCheck}
          tone="emerald"
          label="Đã đóng"
          value={money(sum((t) => t.status === 'paid'))}
          hint={`${rows.filter((t) => t.status === 'paid').length} khoản`}
        />
        <StatCard
          icon={CalendarClock}
          tone="sky"
          label="Hạn đóng kế tiếp"
          value={next ? fmtDate(next.due_date) : '—'}
          hint={next ? `${money(next.amount)} · ${nextDays > 0 ? `còn ${nextDays} ngày` : nextDays === 0 ? 'hôm nay' : `trễ ${-nextDays} ngày`}` : 'Không có khoản sắp đến hạn'}
        />
      </div>
      <TuitionList rows={rows} emptyHint="Học viên này chưa có khoản học phí nào." />
    </>
  )
}

export default function Tuition() {
  const { user } = useAuth()
  return user.role === 'admin' ? <AdminTuition /> : <FamilyTuition />
}
