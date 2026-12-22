import PropTypes from 'prop-types'
import Card from '../ui/Card'

export default function StatCard({ label, value, icon: Icon, tone = 'mint', helper }) {
  const tones = {
    mint: 'bg-mint-300/20 text-[#2e8d77] dark:text-mint-300',
    coral: 'bg-coral/15 text-[#b45d4e] dark:text-[#ffc1b6]',
    amber: 'bg-amber-100 text-amber-700 dark:bg-amber-400/10 dark:text-amber-300',
    slate: 'bg-slate-100 text-slate-600 dark:bg-white/10 dark:text-slate-300',
  }
  return (
    <Card className="p-5">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-xs font-bold uppercase tracking-wide text-slate-400">{label}</p>
          <p className="mt-2 text-3xl font-bold text-ink-900 dark:text-white">{value}</p>
          {helper && <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">{helper}</p>}
        </div>
        {Icon && (
          <span className={`grid h-10 w-10 shrink-0 place-items-center rounded-2xl ${tones[tone]}`}>
            <Icon size={18} />
          </span>
        )}
      </div>
    </Card>
  )
}

StatCard.propTypes = {
  label: PropTypes.string.isRequired,
  value: PropTypes.oneOfType([PropTypes.string, PropTypes.number]).isRequired,
  icon: PropTypes.elementType,
  tone: PropTypes.oneOf(['mint', 'coral', 'amber', 'slate']),
  helper: PropTypes.string,
}
