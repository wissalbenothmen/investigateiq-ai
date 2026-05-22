import React, { Suspense, lazy } from 'react'
import { BrowserRouter, Navigate, NavLink, Route, Routes, useNavigate } from 'react-router-dom'
import { Toaster } from 'react-hot-toast'
import { FolderOpen, LayoutDashboard, LogOut, Search, ShieldCheck } from 'lucide-react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { useAuthStore } from './store/authStore'
import { LoginPage } from './pages/LoginPage'
import { Skeleton } from './design-system/Skeleton'
import { cn } from './lib/cn'

const DashboardPage = lazy(() => import('./pages/DashboardPage'))
const CasesPage = lazy(() => import('./pages/CasesPage'))
const CaseDetailPage = lazy(() => import('./pages/CaseDetailPage'))
const OverviewTab = lazy(() => import('./pages/case-detail/OverviewTab'))
const EntitiesTab = lazy(() => import('./pages/case-detail/EntitiesTab'))
const TimelineTab = lazy(() => import('./pages/case-detail/TimelineTab'))
const DocumentsTab = lazy(() => import('./pages/case-detail/DocumentsTab'))
const CorroborateTab = lazy(() => import('./pages/case-detail/CorroborateTab'))
const AnalyticsTab = lazy(() => import('./pages/case-detail/AnalyticsTab'))

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      staleTime: 30_000,
      refetchOnWindowFocus: false,
    },
  },
})

const NAV = [
  { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/cases',     label: 'Cases',     icon: FolderOpen },
]

const Sidebar: React.FC = () => {
  const { user, logout } = useAuthStore()
  const navigate = useNavigate()
  return (
    <aside className="hidden md:flex w-60 flex-col bg-surface-100 border-r border-surface-300/60 shrink-0">
      <div className="px-4 py-5 border-b border-surface-300/60">
        <div className="flex items-center gap-3">
          <div className="relative w-9 h-9 rounded-xl bg-gradient-brand p-[1.5px]">
            <div className="w-full h-full rounded-xl bg-surface-100 flex items-center justify-center">
              <ShieldCheck size={16} className="text-brand-300" aria-hidden />
            </div>
          </div>
          <div className="min-w-0">
            <div className="text-sm font-bold iiq-gradient-text">InvestigateIQ</div>
            <div className="text-2xs text-zinc-500">AI Investigative Intelligence</div>
          </div>
        </div>
      </div>
      <nav className="flex-1 p-3 space-y-0.5">
        {NAV.map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            className={({ isActive }) => cn(
              'flex items-center gap-2.5 px-3 py-2 rounded-lg text-sm font-medium transition-colors',
              isActive
                ? 'bg-brand-500/15 text-brand-200 border border-brand-500/40'
                : 'text-zinc-400 hover:bg-surface-300/60 hover:text-zinc-200 border border-transparent',
            )}
          >
            <Icon size={16} aria-hidden /> {label}
          </NavLink>
        ))}
      </nav>
      <div className="p-3 border-t border-surface-300/60">
        <div className="px-3 py-2 mb-1">
          <div className="text-xs font-medium text-zinc-100 truncate">{user?.full_name}</div>
          <div className="text-2xs text-zinc-500 truncate capitalize">{user?.role}</div>
        </div>
        <button
          onClick={() => { logout(); navigate('/login') }}
          className="w-full flex items-center gap-2 px-3 py-2 rounded-lg text-xs text-zinc-400 hover:text-zinc-100 hover:bg-surface-300/60 transition-colors"
        >
          <LogOut size={12} aria-hidden /> Sign out
        </button>
      </div>
    </aside>
  )
}

const TopBar: React.FC = () => (
  <header className="h-14 px-4 md:px-6 border-b border-surface-300/60 bg-surface-100/80 backdrop-blur sticky top-0 z-30 flex items-center justify-between">
    <div className="flex items-center gap-2 text-zinc-400 text-sm">
      <Search size={14} aria-hidden />
      <span className="hidden md:inline">Search cases, entities, docs…</span>
      <kbd className="hidden md:inline ml-2 px-1.5 py-0.5 text-2xs font-mono bg-surface-300/60 border border-surface-400/60 rounded text-zinc-500">⌘K</kbd>
    </div>
    <div className="flex items-center gap-2">
      <span className="iiq-shimmer rounded-md px-2 py-1 text-2xs uppercase tracking-wider text-brand-100 border border-brand-500/30">live</span>
    </div>
  </header>
)

const Layout: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <div className="flex min-h-screen bg-surface-50 text-zinc-100">
    <Sidebar />
    <div className="flex-1 flex flex-col min-w-0">
      <TopBar />
      <main className="flex-1 overflow-y-auto">{children}</main>
    </div>
  </div>
)

const PageFallback: React.FC = () => (
  <div className="p-6 space-y-4">
    <Skeleton className="h-10 w-1/3" />
    <Skeleton className="h-72 w-full" />
  </div>
)

const ProtectedRoutes: React.FC = () => {
  const token = useAuthStore(s => s.token)
  if (!token) return <Navigate to="/login" replace />
  return (
    <Layout>
      <Suspense fallback={<PageFallback />}>
        <Routes>
          <Route path="/dashboard" element={<DashboardPage />} />
          <Route path="/cases" element={<CasesPage />} />
          <Route path="/cases/:caseId" element={<CaseDetailPage />}>
            <Route index element={<Navigate to="overview" replace />} />
            <Route path="overview"    element={<OverviewTab />} />
            <Route path="entities"    element={<EntitiesTab />} />
            <Route path="timeline"    element={<TimelineTab />} />
            <Route path="documents"   element={<DocumentsTab />} />
            <Route path="analytics"   element={<AnalyticsTab />} />
            <Route path="corroborate" element={<CorroborateTab />} />
          </Route>
          <Route path="*" element={<Navigate to="/dashboard" replace />} />
        </Routes>
      </Suspense>
    </Layout>
  )
}

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <Toaster
          position="bottom-right"
          toastOptions={{
            style: { background: '#111127', color: '#f4f4f5', border: '1px solid #2d2d44' },
            duration: 3500,
          }}
        />
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/*" element={<ProtectedRoutes />} />
        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  )
}
