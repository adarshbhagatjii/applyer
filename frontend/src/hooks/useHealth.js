import { useQuery } from '@tanstack/react-query'
import { getDetailedHealth, getHealth } from '../api/health'

export function useHealth() {
  return useQuery({
    queryKey: ['health'],
    queryFn: getHealth,
    refetchInterval: 30_000,
  })
}

export function useDetailedHealth() {
  return useQuery({
    queryKey: ['health', 'detailed'],
    queryFn: getDetailedHealth,
    refetchInterval: 30_000,
  })
}
