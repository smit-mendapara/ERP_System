export const EVENT_CATEGORIES = [
  { value: 'ACADEMIC', label: 'Academic' },
  { value: 'CULTURAL', label: 'Cultural' },
  { value: 'SPORTS', label: 'Sports' },
  { value: 'MEETING', label: 'Meeting' },
  { value: 'PTM', label: 'Parent-Teacher Meeting (PTM)' },
  { value: 'HOLIDAY', label: 'Holiday' },
  { value: 'OTHER', label: 'Other' },
]

export const TEACHER_CATEGORIES = [
  { value: 'ACADEMIC', label: 'Academic' },
  { value: 'PTM', label: 'Parent-Teacher Meeting (PTM)' },
  { value: 'OTHER', label: 'Other' },
]

export const AUDIENCE_ROLES = [
  { value: 'ALL', label: 'All (Entire School)' },
  { value: 'STUDENT', label: 'Students' },
  { value: 'PARENT', label: 'Parents' },
  { value: 'TEACHER', label: 'Teachers' },
  { value: 'STAFF', label: 'Staff (Non-teaching)' },
  { value: 'ALUMNI', label: 'Alumni' },
]

export const TEACHER_ROLES = [
  { value: 'STUDENT', label: 'Students' },
  { value: 'PARENT', label: 'Parents' },
  { value: 'TEACHER', label: 'Teachers' },
]

export const CATEGORY_COLORS = {
  ACADEMIC: {
    bg: 'bg-blue-50 text-blue-800 border-blue-200',
    badge: 'bg-blue-100 text-blue-800 border-blue-300',
    dot: 'bg-blue-600',
  },
  CULTURAL: {
    bg: 'bg-purple-50 text-purple-800 border-purple-200',
    badge: 'bg-purple-100 text-purple-800 border-purple-300',
    dot: 'bg-purple-600',
  },
  SPORTS: {
    bg: 'bg-emerald-50 text-emerald-800 border-emerald-200',
    badge: 'bg-emerald-100 text-emerald-800 border-emerald-300',
    dot: 'bg-emerald-600',
  },
  MEETING: {
    bg: 'bg-amber-50 text-amber-800 border-amber-200',
    badge: 'bg-amber-100 text-amber-800 border-amber-300',
    dot: 'bg-amber-600',
  },
  PTM: {
    bg: 'bg-rose-50 text-rose-800 border-rose-200',
    badge: 'bg-rose-100 text-rose-800 border-rose-300',
    dot: 'bg-rose-600',
  },
  HOLIDAY: {
    bg: 'bg-teal-50 text-teal-800 border-teal-200',
    badge: 'bg-teal-100 text-teal-800 border-teal-300',
    dot: 'bg-teal-600',
  },
  OTHER: {
    bg: 'bg-slate-50 text-slate-800 border-slate-200',
    badge: 'bg-slate-100 text-slate-800 border-slate-300',
    dot: 'bg-slate-600',
  },
}
