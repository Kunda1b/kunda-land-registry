import React from 'react';
import {
  LayoutDashboard,
  Map as MapIcon,
  FileText,
  Users,
  History,
  Repeat,
  ShieldCheck,
  AlertCircle,
  Smartphone,
  LineChart,
  Settings,
  Bell,
  Search,
  CheckCircle2,
  Plus,
  Upload,
  ChevronRight,
  ChevronDown,
  Calculator,
  TrendingUp,
  TrendingDown,
  Home,
  Building2,
  MessageSquare,
  UserCog,
  ScrollText,
  Plug,
  Layers,
  MapPinned,
  RefreshCw,
  Server,
  TimerReset,
  ClipboardCheck,
  Clock3,
} from 'lucide-react';
import {
  ResponsiveContainer,
  LineChart as ReLineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  PieChart,
  Pie,
  Cell,
} from 'recharts';
import type { ApiMetrics } from '../api';

const registrationTrend = [
  { month: 'Dec', titles: 4200, parcels: 3800 },
  { month: 'Jan', titles: 4500, parcels: 4100 },
  { month: 'Feb', titles: 4800, parcels: 4300 },
  { month: 'Mar', titles: 5100, parcels: 4600 },
  { month: 'Apr', titles: 5400, parcels: 4900 },
  { month: 'May', titles: 5750, parcels: 5200 },
];

const districtData = [
  { name: 'Kombo South', value: 8586, pct: 35 },
  { name: 'Kombo North', value: 5396, pct: 22 },
  { name: 'Brikama', value: 4414, pct: 18 },
  { name: 'West Coast', value: 3683, pct: 15 },
  { name: 'Other', value: 2453, pct: 10 },
];

const DISTRICT_COLORS = ['#004d33', '#1d4ed8', '#ea580c', '#dc2626', '#94a3b8'];

const trustSegments = [
  { name: 'High', value: 68, fill: '#16a34a' },
  { name: 'Medium', value: 24, fill: '#f59e0b' },
  { name: 'Low', value: 8, fill: '#dc2626' },
];

type QueueRole = 'clerk' | 'surveyor' | 'registrar';

const workflowQueue = {
  clerk: [
    {
      id: 'TRF-2026-0042',
      title: 'Transfer intake review',
      meta: 'Brufut Heights · escrow pending',
      due: 'Today 14:30',
      risk: 'Medium',
    },
    {
      id: 'DOC-2026-0188',
      title: 'Missing identity document',
      meta: 'Serekunda · applicant follow-up',
      due: 'Tomorrow',
      risk: 'Low',
    },
  ],
  surveyor: [
    {
      id: 'CAD-2026-0109',
      title: 'Boundary verification',
      meta: 'Kombo North · overlap check',
      due: 'Today 11:00',
      risk: 'High',
    },
    {
      id: 'CAD-2026-0111',
      title: 'Survey plan georeference',
      meta: 'Brikama · coordinates required',
      due: 'Fri 09:00',
      risk: 'Medium',
    },
  ],
  registrar: [
    {
      id: 'REG-2026-0304',
      title: 'Final title approval',
      meta: 'LR204881 · legal review complete',
      due: 'Today 16:00',
      risk: 'High',
    },
    {
      id: 'REG-2026-0305',
      title: 'Charge registration',
      meta: 'Access Bank · title encumbrance',
      due: 'Tomorrow',
      risk: 'Medium',
    },
  ],
} satisfies Record<QueueRole, Array<{ id: string; title: string; meta: string; due: string; risk: string }>>;

type DashboardProps = {
  onOpenApiDocs: () => void;
};

const Dashboard = ({ onOpenApiDocs }: DashboardProps) => {
  const [activeQueue, setActiveQueue] = React.useState<QueueRole>('registrar');
  const [apiStatus, setApiStatus] = React.useState<'checking' | 'online' | 'offline'>('checking');
  const [lastChecked, setLastChecked] = React.useState<string>('Not checked');
  const [metrics, setMetrics] = React.useState<ApiMetrics>({});
  const [dashboardTime, setDashboardTime] = React.useState<string>('--');

  const checkApiStatus = React.useCallback(async () => {
    setApiStatus('checking');
    try {
      const response = await fetch('/healthz', {
        headers: { 'X-Source': 'registry-dashboard' },
      });
      setApiStatus(response.ok ? 'online' : 'offline');
    } catch {
      setApiStatus('offline');
    } finally {
      setLastChecked(
        new Intl.DateTimeFormat(undefined, {
          hour: '2-digit',
          minute: '2-digit',
        }).format(new Date()),
      );
    }
  }, []);

  React.useEffect(() => {
    checkApiStatus();
    const fetchMetrics = async () => {
      const m = await import('../api').then(mod => mod.getMetrics());
      setMetrics(m);
    };
    fetchMetrics();

    const now = new Date();
    setDashboardTime(
      now.toLocaleDateString(undefined, {
        weekday: 'long',
        day: 'numeric',
        month: 'long',
        year: 'numeric',
      }),
    );
  }, [checkApiStatus]);

  const activeQueueItems = workflowQueue[activeQueue];

  return (
    <div className="flex h-screen bg-[#f1f4f2] font-sans text-slate-900 antialiased">
      <aside className="hidden w-64 shrink-0 flex-col bg-kunda-sidebar text-white lg:flex">
        <div className="flex items-center gap-3 border-b border-white/10 p-6">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-kunda-primary shadow-lg shadow-black/20">
            <Home className="text-white" size={22} strokeWidth={2} />
          </div>
          <div>
            <h1 className="text-lg font-extrabold tracking-tight">KUNDA</h1>
            <p className="-mt-0.5 text-[10px] font-semibold uppercase tracking-[0.14em] text-white/60">
              Land Registry &amp; Verification
            </p>
          </div>
        </div>

        <nav className="flex-1 space-y-6 overflow-y-auto px-3 py-5">
          <div>
            <NavItem
              icon={<LayoutDashboard size={18} />}
              label="Dashboard"
              active
            />
          </div>

          <NavGroup title="Land Registry">
            <NavItem icon={<MapIcon size={18} />} label="Parcels / Map" />
            <NavItem icon={<FileText size={18} />} label="Titles" />
            <NavItem icon={<Building2 size={18} />} label="Properties" />
            <NavItem icon={<History size={18} />} label="Ownership History" />
            <NavItem icon={<FileText size={18} />} label="Documents" />
          </NavGroup>

          <NavGroup title="Transactions">
            <NavItem icon={<Repeat size={18} />} label="Transfers" />
            <NavItem icon={<ShieldCheck size={18} />} label="Charges / Mortgages" />
            <NavItem icon={<Users size={18} />} label="Escrow Transactions" />
          </NavGroup>

          <NavGroup title="Verification">
            <NavItem icon={<CheckCircle2 size={18} />} label="Verifications" />
            <NavItem icon={<AlertCircle size={18} />} label="Claims & Disputes" />
            <NavItem icon={<Smartphone size={18} />} label="Inspectors (Field App)" />
          </NavGroup>

          <NavGroup title="Analytics">
            <NavItem icon={<LineChart size={18} />} label="Market Intelligence" />
            <NavItem icon={<FileText size={18} />} label="Reports" />
          </NavGroup>

          <NavGroup title="System">
            <NavItem icon={<UserCog size={18} />} label="Users & Roles" />
            <NavItem icon={<ScrollText size={18} />} label="Audit Logs" />
            <NavItem icon={<Settings size={18} />} label="Settings" />
            <NavItem icon={<Plug size={18} />} label="Integrations (API)" onClick={onOpenApiDocs} />
          </NavGroup>
        </nav>

        <div className="border-t border-white/10 p-4">
          <div className="rounded-xl border border-white/10 bg-kunda-surface/80 p-4">
            <div className="mb-2 flex items-center gap-2">
              <div className="flex h-7 w-7 items-center justify-center rounded-lg bg-kunda-primary/30 text-xs font-bold text-emerald-200">
                {'</>'}
              </div>
              <span className="text-sm font-bold">Kunda API</span>
            </div>
            <p className="mb-3 text-[11px] leading-relaxed text-white/55">
              Developer access to Kunda Land Registry data
            </p>
            <button
              type="button"
              onClick={onOpenApiDocs}
              className="w-full rounded-lg border border-white/15 bg-kunda-sidebar py-2 text-xs font-semibold text-white transition-colors hover:bg-white/10"
            >
              View API Docs
            </button>
          </div>
          <p className="mt-4 text-center text-[10px] text-white/40">
            © 2026 Kunda. All rights reserved.
          </p>
        </div>
      </aside>

      <main className="flex min-w-0 flex-1 flex-col overflow-hidden">
        <header className="flex min-h-[72px] shrink-0 flex-wrap items-center gap-3 border-b border-slate-200/80 bg-white px-4 py-3 shadow-sm lg:flex-nowrap lg:gap-6 lg:px-6">
          <div className="flex items-center gap-2 lg:hidden">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-kunda-primary text-white shadow-sm">
              <Home size={19} strokeWidth={2.2} />
            </div>
            <div>
              <p className="text-sm font-black leading-none text-kunda-primary">KUNDA</p>
              <p className="mt-1 text-[9px] font-bold uppercase tracking-[0.12em] text-slate-500">
                Registry
              </p>
            </div>
          </div>

          <div className="relative order-3 w-full min-w-0 lg:order-none lg:mx-auto lg:max-w-2xl lg:flex-1">
            <Search
              className="pointer-events-none absolute left-4 top-1/2 h-[18px] w-[18px] -translate-y-1/2 text-slate-400"
              strokeWidth={2}
            />
            <input
              type="search"
              placeholder="Search by title number, parcel ID, owner, location..."
              className="w-full rounded-xl border border-slate-200/90 bg-slate-50 py-3 pl-11 pr-4 text-sm text-slate-800 shadow-inner shadow-slate-200/40 outline-none transition-all placeholder:text-slate-400 focus:border-kunda-primary/40 focus:bg-white focus:ring-2 focus:ring-kunda-primary/15"
            />
          </div>

          <div className="ml-auto flex shrink-0 items-center gap-3 lg:gap-5">
            <ApiStatusPill
              status={apiStatus}
              lastChecked={lastChecked}
              onRefresh={checkApiStatus}
            />
            <button
              type="button"
              className="relative rounded-lg p-2 text-slate-500 transition-colors hover:bg-slate-100 hover:text-kunda-primary"
              aria-label="Notifications"
            >
              <Bell size={20} strokeWidth={2} />
              <span className="absolute -right-0.5 -top-0.5 flex h-[18px] min-w-[18px] items-center justify-center rounded-full border-2 border-white bg-red-500 px-1 text-[10px] font-bold text-white">
                12
              </span>
            </button>
            <button
              type="button"
              className="rounded-lg p-2 text-slate-500 transition-colors hover:bg-slate-100 hover:text-kunda-primary"
              aria-label="Messages"
            >
              <MessageSquare size={20} strokeWidth={2} />
            </button>

            <div className="flex cursor-pointer items-center gap-3 border-l border-slate-200 pl-5">
              <img
                src="https://ui-avatars.com/api/?name=Admin+User&background=004d33&color=fff"
                alt=""
                className="h-10 w-10 rounded-full border border-slate-200 object-cover shadow-sm"
              />
              <div className="hidden text-left sm:block">
                <p className="text-sm font-bold leading-tight text-slate-900">Admin User</p>
                <p className="text-[11px] font-medium text-slate-500">Administrator</p>
              </div>
              <ChevronDown className="hidden text-slate-400 sm:block" size={18} />
            </div>
          </div>
        </header>

        <div className="grid grid-cols-1 gap-3 border-b border-slate-200/60 bg-white/90 px-4 py-4 backdrop-blur-sm sm:flex sm:flex-wrap sm:items-center sm:justify-end sm:px-6">
          <button
            type="button"
            className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-kunda-primary px-4 py-2.5 text-sm font-bold text-white shadow-card transition-colors hover:bg-kunda-primary-hover sm:w-auto"
          >
            <Plus size={18} strokeWidth={2.5} />
            Register New Title
          </button>
          <button
            type="button"
            className="inline-flex w-full items-center justify-center gap-2 rounded-xl border-2 border-kunda-primary bg-white px-4 py-2.5 text-sm font-bold text-kunda-primary transition-colors hover:bg-emerald-50/80 sm:w-auto"
          >
            <Upload size={18} strokeWidth={2.5} />
            Upload Document
          </button>
        </div>

        <div className="flex-1 space-y-6 overflow-y-auto p-6 lg:p-8">
          <div>
            <h2 className="text-2xl font-extrabold tracking-tight text-kunda-primary">
              Welcome back, Admin
            </h2>
            <p className="mt-1 text-sm font-medium text-slate-500">
              {dashboardTime} &middot; Here&apos;s what&apos;s happening with the land registry today.
            </p>
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5">
            <StatCard
              label="Total Parcels"
              value={metrics.parcels_total?.toLocaleString() ?? "24,532"}
              trend="+4.5%"
              trendType="up"
              icon={<MapIcon size={22} className="text-emerald-700" strokeWidth={2} />}
              iconBg="bg-emerald-100"
            />
            <StatCard
              label="Registered Titles"
              value={metrics.titles_total?.toLocaleString() ?? "18,763"}
              trend="+3.2%"
              trendType="up"
              icon={<FileText size={22} className="text-blue-700" strokeWidth={2} />}
              iconBg="bg-blue-100"
            />
            <StatCard
              label="Active Transfers"
              value={metrics.transfers_active?.toLocaleString() ?? "342"}
              trend="+12.8%"
              trendType="up"
              icon={<Repeat size={22} className="text-amber-700" strokeWidth={2} />}
              iconBg="bg-amber-100"
            />
            <StatCard
              label="Verified Properties"
              value={metrics.verified_properties?.toLocaleString() ?? "16,890"}
              trend="+6.7%"
              trendType="up"
              icon={<CheckCircle2 size={22} className="text-emerald-700" strokeWidth={2} />}
              iconBg="bg-emerald-50"
            />
            <StatCard
              label="Disputes"
              value={metrics.disputes_open?.toLocaleString() ?? "27"}
              trend="-15.6%"
              trendType="down"
              icon={<AlertCircle size={22} className="text-red-700" strokeWidth={2} />}
              iconBg="bg-red-100"
            />
          </div>

          <div className="grid grid-cols-1 gap-6 xl:grid-cols-12">
            <div className="rounded-2xl border border-slate-200/90 bg-white p-5 shadow-card xl:col-span-8">
              <div className="mb-4 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                <div>
                  <h3 className="font-bold text-slate-800">Operational Work Queue</h3>
                  <p className="mt-1 text-xs font-medium text-slate-500">
                    Cases grouped by the team responsible for the next action.
                  </p>
                </div>
                <div className="inline-flex rounded-xl border border-slate-200 bg-slate-50 p-1">
                  {(['clerk', 'surveyor', 'registrar'] as QueueRole[]).map((role) => (
                    <button
                      key={role}
                      type="button"
                      onClick={() => setActiveQueue(role)}
                      className={`rounded-lg px-3 py-2 text-xs font-black capitalize transition-colors ${
                        activeQueue === role
                          ? 'bg-white text-kunda-primary shadow-sm'
                          : 'text-slate-500 hover:text-slate-800'
                      }`}
                    >
                      {role}
                    </button>
                  ))}
                </div>
              </div>

              <div className="grid grid-cols-1 gap-3 lg:grid-cols-2">
                {activeQueueItems.map((item) => (
                  <QueueRow key={item.id} {...item} />
                ))}
              </div>
            </div>

            <div className="rounded-2xl border border-slate-200/90 bg-white p-5 shadow-card xl:col-span-4">
              <div className="mb-4 flex items-center justify-between">
                <div>
                  <h3 className="font-bold text-slate-800">SLA Pressure</h3>
                  <p className="mt-1 text-xs font-medium text-slate-500">Urgent cases by stage</p>
                </div>
                <TimerReset size={20} className="text-amber-500" />
              </div>
              <div className="space-y-4">
                <SlaGauge label="Registrar" value={82} />
                <SlaGauge label="Survey" value={64} />
                <SlaGauge label="Document Review" value={41} />
              </div>
            </div>
          </div>

          <div className="grid grid-cols-1 gap-6 xl:grid-cols-12">
            <div className="flex h-[520px] flex-col overflow-hidden rounded-2xl border border-slate-200/90 bg-white shadow-card xl:col-span-6">
              <div className="flex items-center justify-between border-b border-slate-100 px-5 py-4">
                <h3 className="font-bold text-slate-800">Parcel Map</h3>
                <button
                  type="button"
                  className="rounded-lg bg-slate-100 px-3 py-1.5 text-xs font-bold text-slate-600 transition-colors hover:bg-slate-200 hover:text-kunda-primary"
                >
                  View Full Map
                </button>
              </div>
              <div className="relative flex-1 overflow-hidden bg-slate-200">
                <div className="absolute inset-0 bg-[#dbe6e8]">
                  <div className="absolute -left-10 top-24 h-4 w-[120%] rotate-[8deg] bg-white/70" />
                  <div className="absolute -left-16 top-52 h-3 w-[120%] -rotate-[13deg] bg-white/60" />
                  <div className="absolute left-1/3 top-0 h-[120%] w-4 rotate-[18deg] bg-white/70" />
                  <div className="absolute right-16 top-0 h-[120%] w-3 -rotate-[9deg] bg-white/55" />
                  <div className="absolute left-[8%] top-[12%] h-28 w-44 rotate-[-8deg] border border-emerald-900/10 bg-emerald-100/55" />
                  <div className="absolute right-[14%] top-[16%] h-32 w-40 rotate-[7deg] border border-blue-900/10 bg-blue-100/50" />
                  <div className="absolute bottom-[18%] left-[18%] h-36 w-52 rotate-[5deg] border border-amber-900/10 bg-amber-100/45" />
                  <div className="absolute bottom-[10%] right-[12%] h-28 w-48 rotate-[-6deg] border border-slate-900/10 bg-slate-100/70" />
                </div>
                <div className="pointer-events-none absolute inset-0 bg-[radial-gradient(circle_at_30%_20%,rgba(255,255,255,0.55),transparent_32%),linear-gradient(135deg,rgba(0,77,51,0.06),rgba(37,99,235,0.04))]" />

                <div className="absolute left-[18%] top-[28%] h-20 w-24 rotate-6 border-2 border-emerald-500 bg-emerald-400/35 shadow-lg" />
                <div className="absolute right-[22%] top-[40%] h-16 w-20 -rotate-3 border-2 border-amber-400 bg-amber-300/40" />
                <div className="absolute bottom-[30%] left-[35%] h-14 w-14 rotate-12 border-2 border-red-500 bg-red-400/35" />

                <div className="absolute left-1/2 top-1/2 z-10 w-[min(100%-2rem,280px)] -translate-x-1/2 -translate-y-1/2 rounded-2xl border border-slate-200 bg-white p-5 shadow-2xl">
                  <p className="text-[10px] font-bold uppercase tracking-wider text-slate-500">
                    Parcel ID
                  </p>
                  <h4 className="mt-0.5 font-extrabold text-slate-900">PRCL-2024-001234</h4>
                  <div className="mt-3 space-y-2">
                    <div className="flex items-center gap-2 text-[11px] font-medium text-slate-600">
                      <MapIcon size={14} className="shrink-0 text-slate-400" />
                      Brufut, Kombo South
                    </div>
                    <div className="flex items-center gap-2 text-[11px] font-medium text-slate-600">
                      <span className="flex h-4 w-4 items-center justify-center rounded border border-slate-300 text-[8px] font-bold text-slate-500">
                        A
                      </span>
                      Area: 750 sqm
                    </div>
                    <div className="flex items-center gap-2 text-[11px] font-medium text-slate-600">
                      <Users size={14} className="shrink-0 text-slate-400" />
                      <span className="underline decoration-slate-300">Owner: Lamin J. Manneh</span>
                    </div>
                  </div>
                  <button
                    type="button"
                    className="mt-4 w-full rounded-xl bg-kunda-primary py-2.5 text-xs font-extrabold text-white shadow-md transition-colors hover:bg-kunda-primary-hover"
                  >
                    View Details
                  </button>
                </div>

                <div className="absolute left-4 top-4 flex flex-col gap-2">
                  <div className="flex flex-col overflow-hidden rounded-xl border border-slate-200 bg-white shadow-lg">
                    <button
                      type="button"
                      className="border-b border-slate-100 px-3 py-2 text-lg font-bold text-slate-700 hover:bg-slate-50"
                    >
                      +
                    </button>
                    <button
                      type="button"
                      className="px-3 py-2 text-lg font-bold text-slate-700 hover:bg-slate-50"
                    >
                      −
                    </button>
                  </div>
                  <button
                    type="button"
                    className="rounded-xl border border-slate-200 bg-white p-2.5 shadow-lg hover:bg-slate-50"
                    aria-label="Layers"
                  >
                    <Layers size={18} className="text-slate-600" />
                  </button>
                  <button
                    type="button"
                    className="rounded-xl border border-slate-200 bg-white p-2.5 shadow-lg hover:bg-slate-50"
                    aria-label="Locate"
                  >
                    <MapPinned size={18} className="text-slate-600" />
                  </button>
                </div>

                <div className="absolute bottom-4 left-4 right-4 flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-200/80 bg-white/95 px-3 py-2 text-[9px] font-bold uppercase tracking-tight text-slate-600 shadow-lg backdrop-blur-sm">
                  <span className="flex items-center gap-1.5">
                    <span className="h-2.5 w-2.5 rounded-sm bg-emerald-500" /> Registered
                  </span>
                  <span className="flex items-center gap-1.5">
                    <span className="h-2.5 w-2.5 rounded-sm bg-amber-400" /> Under Verification
                  </span>
                  <span className="flex items-center gap-1.5">
                    <span className="h-2.5 w-2.5 rounded-sm bg-red-500" /> Disputed
                  </span>
                  <span className="flex items-center gap-1.5">
                    <span className="h-2.5 w-2.5 rounded-sm bg-slate-300" /> Unregistered
                  </span>
                </div>
              </div>
            </div>

            <div className="flex flex-col gap-6 xl:col-span-4">
              <div className="flex-1 rounded-2xl border border-slate-200/90 bg-white p-6 shadow-card">
                <div className="mb-5 flex items-center justify-between">
                  <h3 className="font-bold text-slate-800">Recent Transactions</h3>
                  <button
                    type="button"
                    className="text-xs font-bold text-kunda-accent hover:underline"
                  >
                    View All
                  </button>
                </div>
                <div className="space-y-4">
                  <TransactionItem
                    type="TRANSFER"
                    id="TRF-2024-000567"
                    date="May 16, 2024"
                    details="From: Ebrima Sanyang → To: Fatou Jallow"
                    property="Property: Title #T-2021-000789"
                    status="Completed"
                    statusColor="bg-emerald-100 text-emerald-800"
                  />
                  <TransactionItem
                    type="MORTGAGE"
                    id="CHG-2024-000234"
                    date="May 15, 2024"
                    details="Lender: Access Bank Gambia"
                    property="Property: Title #T-2020-000456"
                    status="Active"
                    statusColor="bg-blue-50 text-blue-800"
                  />
                  <TransactionItem
                    type="TRANSFER"
                    id="TRF-2024-000566"
                    date="May 14, 2024"
                    details="From: Abdou Ceesay → To: Amie Bojang"
                    property="Property: Title #T-2022-000345"
                    status="Pending"
                    statusColor="bg-amber-50 text-amber-800"
                  />
                  <TransactionItem
                    type="ESCROW"
                    id="ESC-2024-000123"
                    date="May 13, 2024"
                    details="Buyer: Musa Darboe"
                    property="Property: Title #T-2023-000678"
                    status="In Escrow"
                    statusColor="bg-violet-50 text-violet-800"
                  />
                </div>
              </div>
            </div>

            <div className="flex flex-col gap-6 xl:col-span-2">
              <div className="rounded-2xl border border-slate-200/90 bg-white p-5 shadow-card">
                <div className="mb-2 flex items-center justify-between gap-2">
                  <h3 className="text-sm font-bold text-slate-800">Trust Score Overview</h3>
                  <button
                    type="button"
                    className="text-[10px] font-bold text-slate-400 hover:text-kunda-primary"
                  >
                    View Report
                  </button>
                </div>
                <div className="relative mx-auto h-[200px] w-full max-w-[220px]">
                  <ResponsiveContainer width="100%" height="100%">
                    <PieChart>
                      <Pie
                        data={trustSegments}
                        cx="50%"
                        cy="50%"
                        innerRadius={62}
                        outerRadius={78}
                        paddingAngle={2}
                        dataKey="value"
                        stroke="none"
                      >
                        {trustSegments.map((entry, i) => (
                          <Cell key={entry.name} fill={entry.fill} />
                        ))}
                      </Pie>
                      <Tooltip formatter={(v: number) => `${v}%`} />
                    </PieChart>
                  </ResponsiveContainer>
                  <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center pt-1">
                    <span className="text-3xl font-black text-slate-900">82</span>
                    <span className="text-xs font-bold text-slate-400">/ 100</span>
                  </div>
                </div>
                <div className="mt-2 space-y-2.5 border-t border-slate-100 pt-4">
                  <TrustBreakdown
                    color="bg-emerald-500"
                    label="High Trust (75-100)"
                    count="12,890"
                    percent="68%"
                  />
                  <TrustBreakdown
                    color="bg-amber-400"
                    label="Medium Trust (40-74)"
                    count="4,567"
                    percent="24%"
                  />
                  <TrustBreakdown
                    color="bg-red-500"
                    label="Low Trust (0-39)"
                    count="1,233"
                    percent="8%"
                  />
                </div>
              </div>

              <div className="rounded-2xl border border-slate-200/90 bg-white p-5 shadow-card">
                <div className="mb-4 flex items-center justify-between gap-2">
                  <h3 className="text-sm font-bold tracking-tight text-slate-800">System Health</h3>
                  <div className="flex items-center gap-1.5 rounded-full bg-emerald-100 px-2 py-0.5">
                    <span className="h-1.5 w-1.5 rounded-full bg-emerald-500" />
                    <span className="text-[9px] font-bold text-emerald-800">All Operational</span>
                  </div>
                </div>
                <div className="space-y-2">
                  <HealthItem label="API Services" />
                  <HealthItem label="Database" />
                  <HealthItem label="File Storage" />
                  <HealthItem label="Map Services" />
                  <HealthItem label="Authentication" />
                </div>
                <button
                  type="button"
                  className="mt-5 w-full rounded-xl border border-slate-200 py-2 text-xs font-bold text-slate-600 transition-colors hover:bg-slate-50"
                >
                  View Status Page
                </button>
              </div>
            </div>
          </div>

          <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
            <FeatureItem
              icon={<FileText className="text-violet-700" strokeWidth={2} />}
              bg="bg-violet-100"
              label="Title Registry"
              desc="Register and manage land titles"
              linkText="View Title Registry"
            />
            <FeatureItem
              icon={<MapIcon className="text-emerald-700" strokeWidth={2} />}
              bg="bg-emerald-100"
              label="Parcel Mapping"
              desc="View and manage land parcels"
              linkText="View Parcel Mapping"
            />
            <FeatureItem
              icon={<Users className="text-blue-700" strokeWidth={2} />}
              bg="bg-blue-100"
              label="Ownership History"
              desc="Track ownership history and transfers"
              linkText="View Ownership History"
            />
            <FeatureItem
              icon={<History className="text-amber-700" strokeWidth={2} />}
              bg="bg-amber-100"
              label="Documents Vault"
              desc="Secure storage for legal documents"
              linkText="View Documents"
            />
            <FeatureItem
              icon={<CheckCircle2 className="text-emerald-700" strokeWidth={2} />}
              bg="bg-emerald-50"
              label="Verification"
              desc="Verify properties and ownership"
              linkText="Start Verifications"
            />
            <FeatureItem
              icon={<AlertCircle className="text-red-700" strokeWidth={2} />}
              bg="bg-red-100"
              label="Disputes"
              desc="Manage claims and disputes"
              linkText="View Disputes"
            />
          </div>

          <div className="grid grid-cols-1 gap-6 pb-4 lg:grid-cols-12">
            <div className="rounded-2xl border border-slate-200/90 bg-white p-6 shadow-card lg:col-span-5">
              <h3 className="mb-2 font-bold text-slate-800">Registrations Over Time</h3>
              <p className="mb-4 text-xs font-medium text-slate-500">Dec 2023 — May 2024</p>
              <div className="h-56 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <ReLineChart
                    data={registrationTrend}
                    margin={{ top: 8, right: 8, left: -18, bottom: 0 }}
                  >
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
                    <XAxis
                      dataKey="month"
                      tick={{ fontSize: 11, fill: '#64748b', fontWeight: 600 }}
                      axisLine={false}
                      tickLine={false}
                    />
                    <YAxis
                      tick={{ fontSize: 10, fill: '#94a3b8' }}
                      axisLine={false}
                      tickLine={false}
                      tickFormatter={(v) => `${v / 1000}k`}
                    />
                    <Tooltip
                      contentStyle={{
                        borderRadius: 12,
                        border: '1px solid #e2e8f0',
                        fontSize: 12,
                      }}
                    />
                    <Legend
                      wrapperStyle={{ fontSize: 11, fontWeight: 700, paddingTop: 8 }}
                      formatter={(value) =>
                        value === 'titles' ? 'Titles' : 'Parcels'
                      }
                    />
                    <Line
                      type="monotone"
                      dataKey="titles"
                      name="titles"
                      stroke="#004d33"
                      strokeWidth={2.5}
                      dot={{ r: 3, fill: '#004d33', strokeWidth: 0 }}
                      activeDot={{ r: 5 }}
                    />
                    <Line
                      type="monotone"
                      dataKey="parcels"
                      name="parcels"
                      stroke="#2563eb"
                      strokeWidth={2.5}
                      dot={{ r: 3, fill: '#2563eb', strokeWidth: 0 }}
                      activeDot={{ r: 5 }}
                    />
                  </ReLineChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="rounded-2xl border border-slate-200/90 bg-white p-6 shadow-card lg:col-span-4">
              <h3 className="mb-6 font-bold text-slate-800">Registrations by District</h3>
              <div className="flex flex-col items-center gap-4 sm:flex-row sm:items-start sm:justify-center">
                <div className="relative h-44 w-44 shrink-0">
                  <ResponsiveContainer width="100%" height="100%">
                    <PieChart>
                      <Pie
                        data={districtData}
                        cx="50%"
                        cy="50%"
                        innerRadius={48}
                        outerRadius={72}
                        paddingAngle={1}
                        dataKey="value"
                        stroke="#fff"
                        strokeWidth={2}
                      >
                        {districtData.map((_, i) => (
                          <Cell key={districtData[i].name} fill={DISTRICT_COLORS[i % DISTRICT_COLORS.length]} />
                        ))}
                      </Pie>
                      <Tooltip
                        formatter={(value: number, _n, p) => [
                          `${value.toLocaleString()} (${p.payload.pct}%)`,
                          'Registrations',
                        ]}
                      />
                    </PieChart>
                  </ResponsiveContainer>
                  <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center">
                    <span className="text-xl font-black text-slate-900">24,532</span>
                    <span className="text-[9px] font-bold uppercase tracking-widest text-slate-400">
                      Total
                    </span>
                  </div>
                </div>
                <div className="w-full max-w-sm flex-1 space-y-2">
                  {districtData.map((d, i) => (
                    <DistrictBreakdown
                      key={d.name}
                      color={DISTRICT_COLORS[i]}
                      label={d.name}
                      count={d.value.toLocaleString()}
                      percent={`${d.pct}%`}
                    />
                  ))}
                </div>
              </div>
            </div>

            <div className="flex flex-col rounded-2xl border border-slate-200/90 bg-white p-6 shadow-card lg:col-span-3">
              <div className="mb-5 flex items-center justify-between">
                <h3 className="font-bold text-slate-800">Latest Activity</h3>
                <button
                  type="button"
                  className="text-xs font-bold text-kunda-accent hover:underline"
                >
                  View All
                </button>
              </div>
              <div className="flex-1 space-y-4">
                <ActivityItem
                  icon={<Plus size={12} strokeWidth={2.5} />}
                  bg="bg-emerald-100"
                  text="New title T-2024-001234 registered for Parcel PRCL-2024-001234"
                  time="2 min ago"
                />
                <ActivityItem
                  icon={<CheckCircle2 size={12} strokeWidth={2.5} />}
                  bg="bg-emerald-50"
                  text="Verification completed for Property Title #T-2023-000567"
                  time="15 min ago"
                />
                <ActivityItem
                  icon={<FileText size={12} strokeWidth={2.5} />}
                  bg="bg-blue-100"
                  text="Document uploaded: Lease Agreement for Title #T-2021-000789"
                  time="1 hour ago"
                />
                <ActivityItem
                  icon={<Repeat size={12} strokeWidth={2.5} />}
                  bg="bg-amber-100"
                  text="Transfer TRF-2024-000564 completed successfully"
                  time="2 hours ago"
                />
                <ActivityItem
                  icon={<Users size={12} strokeWidth={2.5} />}
                  bg="bg-slate-100"
                  text="New user registered: Lawyer - Ousainou Bah"
                  time="3 hours ago"
                />
              </div>

              <div className="mt-6 border-t border-slate-100 pt-6">
                <h4 className="mb-3 text-xs font-bold uppercase tracking-widest text-slate-400">
                  Quick Access
                </h4>
                <div className="space-y-2">
                  <QuickLink icon={<Search size={14} />} label="Search Titles" />
                  <QuickLink icon={<ShieldCheck size={14} />} label="Verify Property" />
                  <QuickLink icon={<Calculator size={14} />} label="Calculate Stamp Duty" />
                  <QuickLink icon={<LineChart size={14} />} label="Land Value Estimator" />
                </div>
              </div>
            </div>
          </div>
        </div>
      </main>
    </div>
  );
};

function NavGroup({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div className="space-y-1">
      <p className="mb-2 px-3 text-[10px] font-bold uppercase tracking-[0.12em] text-white/40">
        {title}
      </p>
      {children}
    </div>
  );
}

function NavItem({
  icon,
  label,
  active = false,
  onClick,
}: {
  icon: React.ReactNode;
  label: string;
  active?: boolean;
  onClick?: () => void;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      className={`flex w-full cursor-pointer items-center gap-3 rounded-lg px-3 py-2 text-left text-sm transition-colors ${
        active
          ? 'bg-kunda-primary font-semibold text-white shadow-md shadow-black/20'
          : 'font-medium text-white/55 hover:bg-white/10 hover:text-white'
      }`}
    >
      <span className="opacity-90">{icon}</span>
      <span>{label}</span>
    </button>
  );
}

function StatCard({
  label,
  value,
  trend,
  trendType,
  icon,
  iconBg,
}: {
  label: string;
  value: string;
  trend: string;
  trendType: 'up' | 'down';
  icon: React.ReactNode;
  iconBg: string;
}) {
  return (
    <div className="rounded-2xl border border-slate-200/90 bg-white p-5 shadow-card transition-shadow hover:shadow-md">
      <div className="flex items-start gap-4">
        <div
          className={`flex h-12 w-12 shrink-0 items-center justify-center rounded-full ${iconBg}`}
        >
          {icon}
        </div>
        <div className="min-w-0">
          <p className="text-[10px] font-bold uppercase tracking-widest text-slate-500">{label}</p>
          <h4 className="mt-1 text-xl font-black leading-none text-slate-900">{value}</h4>
          <div
            className={`mt-2 flex flex-wrap items-center gap-1 text-[10px] font-extrabold ${
              trendType === 'up' ? 'text-kunda-primary' : 'text-red-600'
            }`}
          >
            {trendType === 'up' ? (
              <TrendingUp size={12} strokeWidth={2.5} />
            ) : (
              <TrendingDown size={12} strokeWidth={2.5} />
            )}
            <span>{trend}</span>
            <span className="font-medium lowercase text-slate-400">from last month</span>
          </div>
        </div>
      </div>
    </div>
  );
}

function TransactionItem({
  type,
  id,
  date,
  details,
  property,
  status,
  statusColor,
}: {
  type: string;
  id: string;
  date: string;
  details: string;
  property: string;
  status: string;
  statusColor: string;
}) {
  const typeStyles =
    type === 'TRANSFER'
      ? 'bg-emerald-100 text-emerald-800'
      : type === 'MORTGAGE'
        ? 'bg-blue-100 text-blue-800'
        : type === 'ESCROW'
          ? 'bg-violet-100 text-violet-800'
          : 'bg-slate-100 text-slate-800';

  return (
    <div className="cursor-pointer rounded-xl border border-transparent bg-slate-50/80 p-3 transition-all hover:border-slate-200 hover:bg-white">
      <div className="mb-2 flex justify-between gap-2">
        <div className="flex flex-wrap items-center gap-2">
          <span
            className={`rounded px-2 py-0.5 text-[9px] font-black tracking-tight ${typeStyles}`}
          >
            {type}
          </span>
          <span className="text-[11px] font-extrabold text-slate-800">{id}</span>
        </div>
        <span className="shrink-0 text-[10px] font-bold text-slate-400">{date}</span>
      </div>
      <div className="flex flex-col gap-2 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="text-[11px] font-medium text-slate-600">{details}</p>
          <p className="mt-0.5 text-[11px] font-medium italic text-slate-400">{property}</p>
        </div>
        <span
          className={`shrink-0 self-start rounded-full px-2.5 py-1 text-[10px] font-black tracking-tight sm:self-end ${statusColor}`}
        >
          {status}
        </span>
      </div>
    </div>
  );
}

function TrustBreakdown({
  color,
  label,
  count,
  percent,
}: {
  color: string;
  label: string;
  count: string;
  percent: string;
}) {
  return (
    <div className="flex items-center justify-between gap-2">
      <div className="flex min-w-0 items-center gap-2">
        <span className={`h-2.5 w-2.5 shrink-0 rounded-full ${color}`} />
        <span className="truncate text-[11px] font-bold text-slate-600">{label}</span>
      </div>
      <div className="shrink-0 text-right">
        <span className="text-[11px] font-black text-slate-900">{count}</span>
        <span className="ml-1.5 text-[10px] font-bold text-slate-400">({percent})</span>
      </div>
    </div>
  );
}

function HealthItem({ label }: { label: string }) {
  return (
    <div className="flex items-center justify-between border-b border-slate-50 py-2 last:border-0">
      <div className="flex items-center gap-2">
        <CheckCircle2 size={14} className="text-emerald-500" strokeWidth={2} />
        <span className="text-[11px] font-bold text-slate-600">{label}</span>
      </div>
      <span className="text-[10px] font-black uppercase tracking-tight text-emerald-600">
        Operational
      </span>
    </div>
  );
}

function FeatureItem({
  icon,
  bg,
  label,
  desc,
  linkText,
}: {
  icon: React.ReactNode;
  bg: string;
  label: string;
  desc: string;
  linkText: string;
}) {
  return (
    <div className="group cursor-pointer rounded-2xl border border-slate-200/90 bg-white p-5 shadow-card transition-all hover:border-kunda-primary/35 hover:shadow-md">
      <div
        className={`mb-4 flex h-10 w-10 items-center justify-center rounded-xl ${bg} transition-transform group-hover:scale-105`}
      >
        {icon}
      </div>
      <h4 className="text-sm font-extrabold leading-tight text-slate-800">{label}</h4>
      <p className="mb-4 mt-1 text-[11px] font-medium leading-relaxed text-slate-500">{desc}</p>
      <div className="flex items-center gap-1 text-xs font-black text-kunda-primary transition-all group-hover:gap-2">
        {linkText}
        <ChevronRight size={14} strokeWidth={2.5} />
      </div>
    </div>
  );
}

function DistrictBreakdown({
  color,
  label,
  count,
  percent,
}: {
  color: string;
  label: string;
  count: string;
  percent: string;
}) {
  return (
    <div className="flex items-center justify-between gap-2">
      <div className="flex min-w-0 items-center gap-2">
        <span className="h-2.5 w-2.5 shrink-0 rounded-full" style={{ backgroundColor: color }} />
        <span className="truncate text-[11px] font-bold text-slate-600">{label}</span>
      </div>
      <span className="shrink-0 text-[11px] font-extrabold text-slate-500">
        {percent}{' '}
        <span className="text-slate-400">({count})</span>
      </span>
    </div>
  );
}

function ActivityItem({
  icon,
  bg,
  text,
  time,
}: {
  icon: React.ReactNode;
  bg: string;
  text: string;
  time: string;
}) {
  return (
    <div className="group flex cursor-pointer gap-3">
      <div
        className={`mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-lg ${bg} text-slate-700 transition-transform group-hover:scale-105`}
      >
        {icon}
      </div>
      <div>
        <p className="text-[11px] font-bold leading-snug text-slate-700">{text}</p>
        <p className="mt-1 text-[10px] font-medium text-slate-400">{time}</p>
      </div>
    </div>
  );
}

function QuickLink({ icon, label }: { icon: React.ReactNode; label: string }) {
  return (
    <div className="flex cursor-pointer items-center justify-between rounded-xl bg-slate-50 p-2.5 transition-colors hover:bg-slate-100">
      <div className="flex items-center gap-3">
        <span className="text-slate-400 transition-colors group-hover:text-kunda-primary">
          {icon}
        </span>
        <span className="text-[11px] font-bold text-slate-700">{label}</span>
      </div>
      <ChevronRight size={14} className="text-slate-300" />
    </div>
  );
}

function ApiStatusPill({
  status,
  lastChecked,
  onRefresh,
}: {
  status: 'checking' | 'online' | 'offline';
  lastChecked: string;
  onRefresh: () => void;
}) {
  const statusStyles = {
    checking: 'bg-amber-50 text-amber-800 border-amber-100',
    online: 'bg-emerald-50 text-emerald-800 border-emerald-100',
    offline: 'bg-red-50 text-red-800 border-red-100',
  }[status];

  const dotStyles = {
    checking: 'bg-amber-400',
    online: 'bg-emerald-500',
    offline: 'bg-red-500',
  }[status];

  return (
    <div className={`hidden items-center gap-2 rounded-xl border px-3 py-2 sm:flex ${statusStyles}`}>
      <Server size={16} strokeWidth={2.3} />
      <div className="leading-none">
        <p className="text-[11px] font-black capitalize">{status === 'checking' ? 'Checking API' : `API ${status}`}</p>
        <p className="mt-1 text-[9px] font-bold opacity-70">{lastChecked}</p>
      </div>
      <span className={`h-2 w-2 rounded-full ${dotStyles}`} />
      <button
        type="button"
        onClick={onRefresh}
        className="rounded-md p-1 transition-colors hover:bg-white/70"
        aria-label="Refresh API status"
      >
        <RefreshCw size={14} strokeWidth={2.4} />
      </button>
    </div>
  );
}

function QueueRow({
  id,
  title,
  meta,
  due,
  risk,
}: {
  id: string;
  title: string;
  meta: string;
  due: string;
  risk: string;
}) {
  const riskStyle =
    risk === 'High'
      ? 'bg-red-50 text-red-700'
      : risk === 'Medium'
        ? 'bg-amber-50 text-amber-700'
        : 'bg-emerald-50 text-emerald-700';

  return (
    <button
      type="button"
      className="group flex min-h-[112px] items-start gap-3 rounded-xl border border-slate-200 bg-slate-50/60 p-4 text-left transition-all hover:border-kunda-primary/30 hover:bg-white hover:shadow-card"
    >
      <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-white text-kunda-primary shadow-sm">
        <ClipboardCheck size={19} strokeWidth={2.3} />
      </div>
      <div className="min-w-0 flex-1">
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-[10px] font-black uppercase tracking-wide text-slate-400">{id}</span>
          <span className={`rounded-full px-2 py-0.5 text-[9px] font-black ${riskStyle}`}>
            {risk}
          </span>
        </div>
        <p className="mt-1 text-sm font-extrabold leading-tight text-slate-800">{title}</p>
        <p className="mt-1 text-[11px] font-medium text-slate-500">{meta}</p>
        <div className="mt-3 flex items-center gap-1.5 text-[10px] font-black uppercase tracking-wide text-slate-400">
          <Clock3 size={13} strokeWidth={2.3} />
          Due {due}
        </div>
      </div>
      <ChevronRight
        size={16}
        className="mt-1 shrink-0 text-slate-300 transition-transform group-hover:translate-x-0.5 group-hover:text-kunda-primary"
      />
    </button>
  );
}

function SlaGauge({ label, value }: { label: string; value: number }) {
  const color = value >= 75 ? 'bg-red-500' : value >= 55 ? 'bg-amber-400' : 'bg-emerald-500';

  return (
    <div>
      <div className="mb-2 flex items-center justify-between">
        <span className="text-xs font-extrabold text-slate-700">{label}</span>
        <span className="text-xs font-black text-slate-500">{value}%</span>
      </div>
      <div className="h-2 overflow-hidden rounded-full bg-slate-100">
        <div className={`h-full rounded-full ${color}`} style={{ width: `${value}%` }} />
      </div>
    </div>
  );
}

export default Dashboard;
