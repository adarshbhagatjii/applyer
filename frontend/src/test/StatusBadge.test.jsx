import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import StatusBadge from '../components/ui/StatusBadge'
import ScoreBar from '../components/ui/ScoreBar'

describe('status badge', () => {
  it('renders known statuses and gracefully handles unknown statuses', () => {
    const { rerender } = render(<StatusBadge status="awaiting_approval" />)
    expect(screen.getByText('Awaiting approval')).toBeInTheDocument()
    rerender(<StatusBadge status="custom_state" />)
    expect(screen.getByText('custom state')).toBeInTheDocument()
  })
})

describe('ScoreBar', () => {
  it('renders a bounded score and feedback', () => {
    render(<ScoreBar label="Accuracy" score={9} max={10} feedback="Grounded in the resume." />)
    expect(screen.getByRole('progressbar', { name: 'Accuracy' })).toHaveAttribute('aria-valuenow', '9')
    expect(screen.getByText('Grounded in the resume.')).toBeInTheDocument()
  })
})
