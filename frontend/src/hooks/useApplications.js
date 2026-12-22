import { useQuery } from '@tanstack/react-query'
import { getApplications } from '../api/applications'

export function useApplications(filters = {}) {
  return useQuery({
    queryKey: ['applications', 'history', filters],
    queryFn: () => getApplications(filters),
  })
}
