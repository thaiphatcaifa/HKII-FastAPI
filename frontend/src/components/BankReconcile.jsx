import { useState } from 'react'
import { Landmark, RefreshCw, Send } from 'lucide-react'
import { api } from '../api'
import { useToast } from './feedback'
import { Badge, EmptyRow, ErrorBox, Field, Loading, Spinner, fmtDate, money, useAsync } from './ui'

const RESULT = {
  matched: { label: 'Đã ghi nhận đóng', tone: 'green' },
  wrong_amount: { label: 'Sai số tiền', tone: 'amber' },
  not_found: { label: 'Không khớp mã', tone: 'red' },
  already_paid: { label: 'Khoản đã đóng', tone: 'gray' },
}

const timeOf = (iso) => `${fmtDate(iso)} ${new Date(iso).toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit' })}`

// Mô phỏng dịch vụ trung gian đẩy thông báo tiền về; hệ thống quét lúc 08:30 hoặc khi bấm "Quét ngay"
export default function BankReconcile({ rows, nameOf, onChanged }) {
  const toast = useToast()
  const notices = useAsync(() => api.get('/tuition/bank-notices'), [])
  const [form, setForm] = useState({ amount: '', content: '' })
  const [busy, setBusy] = useState('')
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value })
  const open = rows.filter((r) => r.status !== 'paid')

  const pick = (e) => {
    const row = open.find((r) => r.id === Number(e.target.value))
    setForm(row ? { amount: String(row.amount), content: `${row.transfer_code} hoc phi` } : { amount: '', content: '' })
  }

  const send = async (e) => {
    e.preventDefault()
    setBusy('send')
    try {
      await api.post('/tuition/bank-notices', { amount: Number(form.amount), content: form.content })
      toast.success('Đã nhận thông báo tiền về. Hệ thống sẽ đối soát khi quét.')
      setForm({ amount: '', content: '' })
      await notices.reload()
    } catch (err) {
      toast.error(err.message)
    } finally {
      setBusy('')
    }
  }

  const scan = async () => {
    setBusy('scan')
    try {
      const r = await api.post('/tuition/reconcile')
      toast.success(`Đã quét: ${r.processed} thông báo, ${r.paid} khoản đã đóng, ${r.overdue} khoản chuyển quá hạn.`)
      await notices.reload()
      onChanged?.()
    } catch (err) {
      toast.error(err.message)
    } finally {
      setBusy('')
    }
  }

  return (
    <div className="card mb-6 animate-pop-in space-y-4">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="font-semibold text-slate-900">Đối soát chuyển khoản (mô phỏng)</h2>
          <p className="text-sm text-slate-500">
            Giả lập ngân hàng báo tiền về. Hệ thống tự quét lúc 08:30 mỗi ngày, khớp mã HP… và đúng số tiền thì ghi nhận đã đóng.
          </p>
        </div>
        <button className="btn-ghost" onClick={scan} disabled={busy === 'scan'}>
          {busy === 'scan' ? <Spinner /> : <RefreshCw className="h-4 w-4" />}
          Quét ngay
        </button>
      </div>
      <form onSubmit={send} className="flex flex-wrap items-end gap-3">
        <Field label="Điền nhanh từ khoản">
          <select className="input !w-64" onChange={pick} defaultValue="">
            <option value="">— Chọn khoản chưa đóng —</option>
            {open.map((r) => (
              <option key={r.id} value={r.id}>
                {r.transfer_code} · {nameOf(r.student_id)} · {money(r.amount)}
              </option>
            ))}
          </select>
        </Field>
        <Field label="Số tiền (₫)">
          <input className="input !w-40" type="number" min="1" value={form.amount} onChange={set('amount')} required />
        </Field>
        <Field label="Nội dung chuyển khoản">
          <input className="input !w-56" value={form.content} onChange={set('content')} required maxLength={200} />
        </Field>
        <button className="btn-ghost" disabled={busy === 'send'}>
          {busy === 'send' ? <Spinner /> : <Send className="h-4 w-4" />}
          Báo tiền về
        </button>
      </form>
      <ErrorBox message={notices.error} />
      {notices.loading ? (
        <Loading />
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead className="border-b border-slate-200">
              <tr>
                <th className="th">Nhận lúc</th>
                <th className="th">Nội dung</th>
                <th className="th text-right">Số tiền</th>
                <th className="th">Kết quả</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {(notices.data || []).slice(0, 8).map((n) => (
                <tr key={n.id}>
                  <td className="td whitespace-nowrap text-slate-500">{timeOf(n.received_at)}</td>
                  <td className="td">
                    <Landmark className="mr-1.5 inline h-4 w-4 text-slate-400" />
                    {n.content}
                  </td>
                  <td className="td text-right tabular-nums">{money(n.amount)}</td>
                  <td className="td">
                    {n.result ? <Badge tone={RESULT[n.result].tone}>{RESULT[n.result].label}</Badge> : <Badge tone="blue">Chờ quét</Badge>}
                  </td>
                </tr>
              ))}
              {(notices.data || []).length === 0 && <EmptyRow cols={4}>Chưa có thông báo tiền về nào.</EmptyRow>}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
