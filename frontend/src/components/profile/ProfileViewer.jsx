import PropTypes from 'prop-types'
import { BriefcaseBusiness, GraduationCap, FolderKanban, ExternalLink } from 'lucide-react'
import Card from '../ui/Card'
import ProfileSection from './ProfileSection'
import { toArray } from '../../lib/utils'

export default function ProfileViewer({ profile }) {
  const workExperience = toArray(profile?.work_experience)
  const education = toArray(profile?.education)
  const projects = toArray(profile?.projects)

  return (
    <div className="space-y-5">
      {workExperience.length > 0 && (
        <ProfileSection title="Work Experience">
          <div className="space-y-3">
            {workExperience.map((job, index) => (
              <Card as="article" key={`${job?.company ?? 'job'}-${index}`} className="p-4 shadow-none">
                <div className="flex items-start gap-3">
                  <span className="grid h-9 w-9 shrink-0 place-items-center rounded-xl bg-mint-300/20 text-[#2e8d77]">
                    <BriefcaseBusiness size={17} />
                  </span>
                  <div className="min-w-0">
                    <h3 className="font-bold text-ink-900 dark:text-white">{job?.position || 'Position unavailable'}</h3>
                    <p className="text-sm text-slate-500 dark:text-slate-400">
                      {job?.company || 'Company unavailable'}{job?.location ? ` · ${job.location}` : ''}
                    </p>
                    {job?.description && <p className="mt-2 text-sm leading-6">{job.description}</p>}
                  </div>
                </div>
              </Card>
            ))}
          </div>
        </ProfileSection>
      )}

      {education.length > 0 && (
        <ProfileSection title="Education">
          <div className="grid gap-3 sm:grid-cols-2">
            {education.map((item, index) => (
              <Card as="article" key={`${item?.institution ?? 'school'}-${index}`} className="p-4 shadow-none">
                <GraduationCap size={18} className="text-mint-500" />
                <h3 className="mt-2 font-bold text-ink-900 dark:text-white">{item?.institution || 'Institution unavailable'}</h3>
                <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
                  {[item?.degree, item?.field_of_study].filter(Boolean).join(' · ') || 'Degree unavailable'}
                </p>
              </Card>
            ))}
          </div>
        </ProfileSection>
      )}

      {projects.length > 0 && (
        <ProfileSection title="Projects">
          <div className="grid gap-3 sm:grid-cols-2">
            {projects.map((project, index) => (
              <Card as="article" key={`${project?.name ?? 'project'}-${index}`} className="p-4 shadow-none">
                <FolderKanban size={18} className="text-mint-500" />
                <div className="mt-2 flex items-center justify-between gap-2">
                  <h3 className="font-bold text-ink-900 dark:text-white">{project?.name || 'Project unavailable'}</h3>
                  {project?.url && (
                    <a href={project.url} target="_blank" rel="noreferrer" aria-label={`Open ${project.name || 'project'}`}>
                      <ExternalLink size={15} />
                    </a>
                  )}
                </div>
                {project?.description && <p className="mt-2 text-sm leading-6">{project.description}</p>}
              </Card>
            ))}
          </div>
        </ProfileSection>
      )}
    </div>
  )
}

ProfileViewer.propTypes = {
  profile: PropTypes.object,
}
