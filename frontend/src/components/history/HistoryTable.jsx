import PropTypes from 'prop-types'
import { useNavigate } from 'react-router-dom'
import StatusBadge from '../ui/StatusBadge'
import { formatDate, formatScore } from '../../lib/formatters'

export default function HistoryTable({ items = [] }) {
  const navigate = useNavigate()
  return (
    <div className="overflow-x-auto">
      <table className="w-full min-w-[760px] border-collapse text-left">
        <thead>
          <tr className="border-b border-slate-200 text-xs uppercase tracking-wide text-slate-400 dark:border-white/10">
            <th className="px-4 py-3 font-bold">Company</th>
            <th className="px-4 py-3 font-bold">Job title</th>
            <th className="px-4 py-3 font-bold">HR email</th>
            <th className="px-4 py-3 font-bold">Status</th>
            <th className="px-4 py-3 font-bold">Score</th>
            <th className="px-4 py-3 font-bold">Date</th>
          </tr>
        </thead>
        <tbody>
          {items.map((item) => (
            <tr
              key={item?.thread_id || item?.id}
              tabIndex={0}
              role="link"
              aria-label={`Open ${item?.company || 'application'} ${item?.job_title || ''}`}
              onClick={() => item?.thread_id && navigate(`/apply/${item.thread_id}`)}
              onKeyDown={(event) => {
                if ((event.key === 'Enter' || event.key === ' ') && item?.thread_id) {
                  event.preventDefault()
                  navigate(`/apply/${item.thread_id}`)
                }
              }}
              className="cursor-pointer border-b border-slate-100 transition hover:bg-mint-300/5 dark:border-white/[0.06]"
            >
              <td className="px-4 py-4 font-bold text-ink-900 dark:text-white">{item?.company || 'Unknown'}</td>
              <td className="px-4 py-4 text-sm text-slate-600 dark:text-slate-300">{item?.job_title || 'Unknown role'}</td>
              <td className="px-4 py-4 text-sm text-slate-500 dark:text-slate-400">{item?.hr_email || 'Not found'}</td>
              <td className="px-4 py-4"><StatusBadge status={item?.status} /></td>
              <td className="px-4 py-4 font-mono text-sm text-slate-600 dark:text-slate-300">
                {formatScore(item?.overall_score)}
              </td>
              <td className="px-4 py-4 text-sm text-slate-500 dark:text-slate-400">
                {formatDate(item?.created_at)}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

HistoryTable.propTypes = {
  items: PropTypes.arrayOf(PropTypes.object),
}
