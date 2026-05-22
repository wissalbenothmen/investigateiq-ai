/* Centralized design tokens. Import from here instead of redeclaring colour maps per page. */

export const STATUS_COLOR: Record<string, string> = {
  active:    'bg-success-500/15 text-success-400 border border-success-500/30',
  archived:  'bg-zinc-500/15 text-zinc-300 border border-zinc-500/30',
  closed:    'bg-info-500/15 text-info-400 border border-info-500/30',
  suspended: 'bg-warning-500/15 text-warning-400 border border-warning-500/30',
}

export const CLASS_COLOR: Record<string, string> = {
  public:        'bg-zinc-500/15 text-zinc-300 border border-zinc-500/30',
  restricted:    'bg-warning-500/15 text-warning-400 border border-warning-500/30',
  confidential:  'bg-brand-500/15 text-brand-300 border border-brand-500/30',
  top_secret:    'bg-danger-500/15 text-danger-400 border border-danger-500/30',
}

export const SIG_COLOR: Record<string, string> = {
  low:      'bg-zinc-700/40 text-zinc-300 border border-zinc-600/40',
  medium:   'bg-info-500/15 text-info-400 border border-info-500/30',
  high:     'bg-warning-500/15 text-warning-400 border border-warning-500/30',
  critical: 'bg-danger-500/15 text-danger-400 border border-danger-500/30',
}

export const RISK_COLOR: Record<string, string> = {
  unknown:  'bg-zinc-700/40 text-zinc-300 border border-zinc-600/40',
  low:      'bg-success-500/15 text-success-400 border border-success-500/30',
  medium:   'bg-warning-500/15 text-warning-400 border border-warning-500/30',
  high:     'bg-danger-500/15 text-danger-400 border border-danger-500/30',
  critical: 'bg-danger-600/25 text-danger-300 border border-danger-500/50',
}

export const TLP_COLOR: Record<string, string> = {
  white:  'bg-zinc-200 text-zinc-900 border border-zinc-300',
  green:  'bg-success-500/15 text-success-400 border border-success-500/30',
  amber:  'bg-warning-500/15 text-warning-400 border border-warning-500/30',
  red:    'bg-danger-500/15 text-danger-400 border border-danger-500/30',
}

export const ENTITY_TYPE_COLOR: Record<string, { bg: string; border: string; text: string; dot: string }> = {
  person:       { bg: 'bg-brand-500/12', border: 'border-brand-500/40', text: 'text-brand-300', dot: 'bg-brand-400' },
  organization: { bg: 'bg-info-500/12',  border: 'border-info-500/40',  text: 'text-info-400',  dot: 'bg-info-400' },
  location:     { bg: 'bg-accent-500/12',border: 'border-accent-500/40',text: 'text-accent-400',dot: 'bg-accent-400' },
  asset:        { bg: 'bg-warning-500/12',border:'border-warning-500/40',text:'text-warning-400',dot:'bg-warning-400' },
  event:        { bg: 'bg-danger-500/12', border:'border-danger-500/40', text:'text-danger-400', dot:'bg-danger-400' },
}

export const ENTITY_TYPE_LABEL: Record<string, string> = {
  person: 'Person', organization: 'Organization', location: 'Location', asset: 'Asset', event: 'Event',
}
