import { useState } from 'react'
import { ChevronRight, Mail, Send } from 'lucide-react'
import { api } from '../api'
import { useAuth } from '../auth'
import { useToast } from '../components/feedback'
import { Badge, EmptyState, ErrorBox, Field, Loading, PageTitle, Spinner, fmtDate, useAsync } from '../components/ui'
import { tx } from '../i18n'

const STATUS = {
  sent: { label: tx('Đã gửi'), tone: 'green' },
  simulated: { label: tx('Mô phỏng (chưa cấu hình SMTP)'), tone: 'blue' },
  no_email: { label: tx('Giáo viên chưa có email'), tone: 'amber' },
  failed: { label: tx('Gửi lỗi'), tone: 'red' },
}

// Hôm qua theo giờ máy, dạng YYYY-MM-DD cho ô chọn ngày
const yesterday = () => {
  const d = new Date()
  d.setDate(d.getDate() - 1)
  const pad = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`
}

// Email gợi ý hành động: hệ thống tự quét 07:00 (giờ Việt Nam) ngày hôm sau mỗi buổi dạy
export default function Notifications() {
  const { user } = useAuth()
  const toast = useToast()
  const emails = useAsync(() => api.get('/notifications/emails'), [])
  const [day, setDay] = useState(yesterday())
  const [busy, setBusy] = useState(false)

  const run = async (e) => {
    e.preventDefault()
    setBusy(true)
    try {
      const r = await api.post(`/notifications/teacher-digest?session_date=${day}`)
      const made = r.sent + r.simulated + r.no_email + r.failed
      toast.success(
        r.classes === 0
          ? tx('Ngày này không lớp nào có lịch dạy.')
          : tx('{0} lớp có lịch: {1} email mới, {2} đã có sẵn, {3} lớp không có học viên cần chú ý.', [r.classes, made, r.skipped, r.no_concern]),
      )
      await emails.reload()
    } catch (err) {
      toast.error(err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <>
      <PageTitle
        title={tx('Email nhắc việc')}
        subtitle={tx('Gợi ý hành động cho giáo viên, tự quét 07:00 (giờ Việt Nam) ngày hôm sau mỗi buổi dạy.')}
      />
      {user.role === 'admin' && (
        <form onSubmit={run} className="card mb-6 flex flex-wrap items-end gap-3">
          <Field label={tx('Buổi dạy ngày')}>
            <input className="input" type="date" value={day} onChange={(e) => setDay(e.target.value)} required />
          </Field>
          <button className="btn-primary" disabled={busy}>
            {busy ? <Spinner /> : <Send className="h-4 w-4" />}{tx('Quét và gửi ngay')}</button>
          <p className="text-xs text-slate-500">{tx('Chạy lại cùng ngày không gửi trùng.')}</p>
        </form>
      )}
      <ErrorBox message={emails.error} />
      {emails.loading ? (
        <Loading />
      ) : (emails.data || []).length === 0 ? (
        <EmptyState icon={Mail} title={tx('Chưa có email nào')}>{tx('Email xuất hiện sau lần quét đầu tiên của một ngày có lịch dạy.')}</EmptyState>
      ) : (
        <div className="space-y-2">
          {emails.data.map((m) => (
            <details key={m.id} className="group card overflow-hidden !p-0">
              <summary className="flex cursor-pointer list-none flex-wrap items-center gap-3 px-4 py-3 hover:bg-slate-50 [&::-webkit-details-marker]:hidden">
                <Mail className="h-4 w-4 shrink-0 text-brand-700" />
                <span className="min-w-0 flex-1">
                  <span className="block text-sm font-semibold text-slate-900">{m.subject}</span>
                  <span className="block text-xs text-slate-500">{tx('Gửi ')}{m.teacher_name || '—'} {m.to_email ? `<${m.to_email}>` : ''}{tx(' · buổi ')}{fmtDate(m.session_date)}
                  </span>
                </span>
                <Badge tone={STATUS[m.status]?.tone || 'gray'}>{STATUS[m.status]?.label || m.status}</Badge>
                <ChevronRight className="h-4 w-4 text-slate-400 transition-transform group-open:rotate-90" />
              </summary>
              <pre className="whitespace-pre-wrap border-t border-slate-100 px-4 py-4 font-sans text-sm text-slate-700">{m.body}</pre>
            </details>
          ))}
        </div>
      )}
    </>
  )
}
