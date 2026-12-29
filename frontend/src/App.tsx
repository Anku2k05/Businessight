
import { useEffect, useState } from "react";
import AuthPage from "./AuthPage";
import DatasetsPage from "./components/DatasetsPage";
import { getCurrentUser, logout, type User } from "./api/auth";
import {
  getOrganizations,
  createOrganization,
  type Organization,
} from "./api/organizations";
import DataCleaningPage from "./components/DataCleaningPage";
import {
  Activity,
  BarChart3,
  Bell,
  BrainCircuit,
  ChevronDown,
  CircleHelp,
  Database,
  FileSpreadsheet,
  LayoutDashboard,
  LogOut,
  Menu,
  Plus,
  Search,
  Settings,
  Sparkles,
  Upload,
  WandSparkles,
  X,
} from "lucide-react";
import AnalyticsPage from "./components/AnalyticsPage";
import "./App.css";

type Page =
  | "Overview"
  | "Datasets"
  | "Data Cleaning"
  | "Analytics"
  | "Dashboards"
  | "Business Insights";

interface DashboardProps {
  user: User;
  onLogout: () => void;
}

const navigation = [
  {
    title: "WORKSPACE",
    items: [
      { name: "Overview", icon: LayoutDashboard },
      { name: "Datasets", icon: Database },
      { name: "Data Cleaning", icon: WandSparkles },
    ],
  },
  {
    title: "ANALYTICS",
    items: [
      { name: "Analytics", icon: BarChart3 },
      { name: "Dashboards", icon: FileSpreadsheet },
      { name: "Business Insights", icon: BrainCircuit },
    ],
  },
];

function App() {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const token = localStorage.getItem("access_token");

    if (!token) {
      setLoading(false);
      return;
    }

    getCurrentUser()
      .then((currentUser) => setUser(currentUser))
      .catch(() => {
        logout();
        setUser(null);
      })
      .finally(() => setLoading(false));
  }, []);

  const handleLogout = () => {
    logout();
    setUser(null);
  };

  if (loading) {
    return (
      <div className="auth-loading">
        <div className="loading-spinner" />
        <p>Loading InsightFlow AI...</p>
      </div>
    );
  }

  if (!user) {
  return <AuthPage onAuthenticated={setUser} />;
}

  return <Dashboard user={user} onLogout={handleLogout} />;
}

function Dashboard({ user, onLogout }: DashboardProps) {
  const [activePage, setActivePage] = useState<Page>("Overview");
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const [organizations, setOrganizations] = useState<Organization[]>([]);
  const [selectedOrganization, setSelectedOrganization] =
    useState<Organization | null>(null);

  const [loadingOrganizations, setLoadingOrganizations] = useState(true);

  const [showCreateWorkspace, setShowCreateWorkspace] = useState(false);
  const [workspaceName, setWorkspaceName] = useState("");
  const [creatingWorkspace, setCreatingWorkspace] = useState(false);
  const [workspaceError, setWorkspaceError] = useState("");

  useEffect(() => {
    getOrganizations()
      .then((data) => {
        setOrganizations(data);

        const savedOrganizationId = localStorage.getItem(
          "selected_organization_id"
        );

        const savedOrganization = data.find(
          (org) => org.id === savedOrganizationId
        );

        const organization = savedOrganization ?? data[0] ?? null;

        setSelectedOrganization(organization);

        if (organization) {
          localStorage.setItem(
            "selected_organization_id",
            organization.id
          );
        }
      })
      .catch((error) => {
        console.error("Failed to load organizations:", error);
      })
      .finally(() => {
        setLoadingOrganizations(false);
      });
  }, []);

  const handleSelectOrganization = (organizationId: string) => {
    const organization = organizations.find(
      (org) => org.id === organizationId
    );

    if (!organization) return;

    setSelectedOrganization(organization);

    localStorage.setItem(
      "selected_organization_id",
      organization.id
    );
  };

  const handleCreateWorkspace = async () => {
    if (workspaceName.trim().length < 2) {
      setWorkspaceError(
        "Workspace name must be at least 2 characters."
      );
      return;
    }

    try {
      setCreatingWorkspace(true);
      setWorkspaceError("");

      const organization = await createOrganization({
        name: workspaceName.trim(),
      });

      setOrganizations((previous) => [...previous, organization]);
      setSelectedOrganization(organization);

      localStorage.setItem(
        "selected_organization_id",
        organization.id
      );

      setWorkspaceName("");
      setShowCreateWorkspace(false);
    } catch (error: any) {
      setWorkspaceError(
        error.response?.data?.detail ??
          "Failed to create workspace. Please try again."
      );
    } finally {
      setCreatingWorkspace(false);
    }
  };

  return (
    <div className="app-shell">
      {/* Sidebar */}
      <aside className={`sidebar ${sidebarOpen ? "sidebar-open" : ""}`}>
        <div className="sidebar-header">
          <div className="brand-icon">
            <Activity size={22} />
          </div>

          <div className="brand-text">
            <strong>InsightFlow</strong>
            <span>AI Analytics Platform</span>
          </div>

          <button
            className="sidebar-close"
            onClick={() => setSidebarOpen(false)}
            aria-label="Close sidebar"
          >
            <X size={18} />
          </button>
        </div>

        {/* Workspace selector */}
        <div className="workspace-selector">
          <div className="workspace-avatar">
            {selectedOrganization?.name.charAt(0).toUpperCase() ?? "W"}
          </div>

          <div className="workspace-info">
            <strong>
              {loadingOrganizations
                ? "Loading workspaces..."
                : selectedOrganization?.name ?? "No workspace"}
            </strong>

            <span>
              {selectedOrganization
                ? "Organization workspace"
                : "Create a workspace"}
            </span>
          </div>

          <ChevronDown size={16} className="workspace-chevron" />

          <select
            className="workspace-dropdown"
            aria-label="Select workspace"
            value={selectedOrganization?.id ?? ""}
            onChange={(event) =>
              handleSelectOrganization(event.target.value)
            }
            disabled={loadingOrganizations || organizations.length === 0}
          >
            {organizations.length === 0 && (
              <option value="">No workspaces</option>
            )}

            {organizations.map((organization) => (
              <option
                key={organization.id}
                value={organization.id}
              >
                {organization.name}
              </option>
            ))}
          </select>

          <button
            className="workspace-add"
            title="Create workspace"
            aria-label="Create workspace"
            onClick={() => {
              setWorkspaceError("");
              setShowCreateWorkspace(true);
            }}
          >
            <Plus size={17} />
          </button>
        </div>

        {/* Navigation */}
        <nav className="sidebar-nav">
          {navigation.map((section) => (
            <div className="nav-section" key={section.title}>
              <div className="nav-section-title">
                {section.title}
              </div>

              {section.items.map((item) => {
                const Icon = item.icon;

                return (
                  <button
                    key={item.name}
                    className={`nav-item ${
                      activePage === item.name ? "active" : ""
                    }`}
                    onClick={() => {
                      setActivePage(item.name as Page);
                      setSidebarOpen(false);
                    }}
                  >
                    <Icon size={18} />
                    <span>{item.name}</span>
                  </button>
                );
              })}
            </div>
          ))}
        </nav>

        {/* Sidebar bottom */}
        <div className="sidebar-bottom">
          <button className="nav-item">
            <CircleHelp size={18} />
            <span>Help & Support</span>
          </button>

          <button className="nav-item">
            <Settings size={18} />
            <span>Settings</span>
          </button>

          <div className="sidebar-user">
            <div className="user-avatar">
              {user.full_name.charAt(0).toUpperCase()}
            </div>

            <div className="user-info">
              <strong>{user.full_name}</strong>
              <span>{user.email}</span>
            </div>

            <button
              className="logout-button"
              title="Logout"
              onClick={onLogout}
            >
              <LogOut size={17} />
            </button>
          </div>
        </div>
      </aside>

      {/* Mobile sidebar overlay */}
      {sidebarOpen && (
        <div
          className="sidebar-overlay"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Main content */}
      <main className="main-content">
        <header className="topbar">
          <div className="topbar-left">
            <button
              className="mobile-menu-button"
              onClick={() => setSidebarOpen(true)}
              aria-label="Open sidebar"
            >
              <Menu size={21} />
            </button>

            <div className="breadcrumb">
              <span>Workspace</span>
              <span className="breadcrumb-divider">/</span>
              <strong>{activePage}</strong>
            </div>
          </div>

          <div className="topbar-right">
            <div className="search-box">
              <Search size={17} />
              <input
                type="text"
                placeholder="Search anything..."
                aria-label="Search"
              />
              <kbd>⌘ K</kbd>
            </div>

            <button
              className="topbar-icon-button"
              title="Notifications"
            >
              <Bell size={19} />
              <span className="notification-dot" />
            </button>

            <div className="topbar-avatar">
              {user.full_name.charAt(0).toUpperCase()}
            </div>
          </div>
        </header>

        <div className="page-content">
          {activePage === "Overview" ? (
            <OverviewPage
              user={user}
              organization={selectedOrganization}
              onNavigate={setActivePage}
            />
          ) : activePage === "Datasets" ? (
            selectedOrganization ? (
              <DatasetsPage organizationId={selectedOrganization.id} />
            ) : (
              <p>Please select or create a workspace first.</p>
            )
          ) : activePage === "Data Cleaning" ? (
            selectedOrganization ? (
              <DataCleaningPage organizationId={selectedOrganization.id} />
            ) : (
              <p>Please select or create a workspace first.</p>
            )
          ) : activePage === "Analytics" ? (
            selectedOrganization ? (
               <AnalyticsPage organizationId={selectedOrganization.id} />
            ) : (
               <p>Please select or create a workspace first.</p>
          )

          ) : (
            <SectionPage
              page={activePage}
              organization={selectedOrganization}
            />
          )}
        </div>
      </main>

      {/* Create workspace modal */}
      {showCreateWorkspace && (
        <div
          className="modal-overlay"
          onClick={() => setShowCreateWorkspace(false)}
        >
          <div
            className="workspace-modal"
            onClick={(event) => event.stopPropagation()}
          >
            <div className="modal-header">
              <h2>Create workspace</h2>

              <button
                className="icon-button"
                aria-label="Close modal"
                onClick={() => {
                  setShowCreateWorkspace(false);
                  setWorkspaceError("");
                }}
              >
                <X size={18} />
              </button>
            </div>

            <p>
              Create a workspace to organize your datasets and
              analytics.
            </p>

            <label htmlFor="workspace-name">
              Workspace name
            </label>

            <input
              id="workspace-name"
              type="text"
              placeholder="e.g. Sales Analytics"
              value={workspaceName}
              onChange={(event) =>
                setWorkspaceName(event.target.value)
              }
              onKeyDown={(event) => {
                if (event.key === "Enter") {
                  handleCreateWorkspace();
                }
              }}
              autoFocus
            />

            {workspaceError && (
              <p className="workspace-error">{workspaceError}</p>
            )}

            <div className="modal-actions">
              <button
                className="secondary-button"
                onClick={() => {
                  setShowCreateWorkspace(false);
                  setWorkspaceError("");
                }}
              >
                Cancel
              </button>

              <button
                className="primary-button"
                onClick={handleCreateWorkspace}
                disabled={creatingWorkspace}
              >
                {creatingWorkspace
                  ? "Creating..."
                  : "Create workspace"}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

interface OverviewPageProps {
  user: User;
  organization: Organization | null;
  onNavigate: (page: Page) => void;
}

function OverviewPage({
  user,
  organization,
  onNavigate,
}: OverviewPageProps) {
  return (
    <>
      <div className="page-heading">
        <div>
          <h1>Good to see you, {user.full_name.split(" ")[0]} 👋</h1>
          <p>
            Here's what's happening in your workspace today.
          </p>
        </div>

        <button
          className="primary-button"
          onClick={() => onNavigate("Datasets")}
        >
          <Upload size={17} />
          Upload Dataset
        </button>
      </div>

      <div className="welcome-banner">
        <div className="welcome-banner-content">
          <div className="welcome-tag">
            <Sparkles size={14} />
            AI-Powered Analytics
          </div>

          <h2>Turn your data into meaningful insights.</h2>

          <p>
            Upload your datasets, improve data quality, explore
            analytics, and discover insights that support better
            business decisions.
          </p>

          <button
            className="welcome-button"
            onClick={() => onNavigate("Datasets")}
          >
            Get Started
          </button>
        </div>

        <div className="welcome-banner-art">
          <div className="art-circle art-circle-one" />
          <div className="art-circle art-circle-two" />

          <div className="art-chart">
            <BarChart3 size={76} strokeWidth={1.5} />
          </div>
        </div>
      </div>

      <div className="section-heading">
        <div>
          <h2>Workspace Overview</h2>
          <p>
            {organization?.name ??
              "Your workspace activity and analytics"}
          </p>
        </div>
      </div>

      <div className="stats-grid">
        <StatCard
          title="Total Datasets"
          value="0"
          description="Datasets uploaded"
          icon={<Database size={20} />}
          color="blue"
        />

        <StatCard
          title="Data Quality"
          value="--"
          description="Average quality score"
          icon={<Activity size={20} />}
          color="green"
        />

        <StatCard
          title="Analytics"
          value="0"
          description="Reports generated"
          icon={<BarChart3 size={20} />}
          color="purple"
        />

        <StatCard
          title="AI Insights"
          value="0"
          description="Insights discovered"
          icon={<BrainCircuit size={20} />}
          color="orange"
        />
      </div>

      <div className="overview-grid">
        <div className="content-card">
          <div className="card-heading">
            <div>
              <h3>Quick Actions</h3>
              <p>Start working with your data</p>
            </div>
          </div>

          <div className="quick-actions">
            <QuickAction
              icon={<Upload size={20} />}
              title="Upload Dataset"
              description="Import CSV or Excel files"
              onClick={() => onNavigate("Datasets")}
            />

            <QuickAction
              icon={<WandSparkles size={20} />}
              title="Clean Your Data"
              description="Review and approve cleaning"
              onClick={() => onNavigate("Data Cleaning")}
            />

            <QuickAction
              icon={<BarChart3 size={20} />}
              title="Explore Analytics"
              description="Analyze trends and metrics"
              onClick={() => onNavigate("Analytics")}
            />

            <QuickAction
              icon={<BrainCircuit size={20} />}
              title="Business Insights"
              description="Investigate business questions"
              onClick={() => onNavigate("Business Insights")}
            />
          </div>
        </div>

        <div className="content-card">
          <div className="card-heading">
            <div>
              <h3>Recent Activity</h3>
              <p>Your latest workspace updates</p>
            </div>
          </div>

          <div className="empty-state">
            <div className="empty-state-icon">
              <Activity size={24} />
            </div>

            <h4>No activity yet</h4>

            <p>
              Upload your first dataset to start exploring
              your data.
            </p>

            <button
              className="secondary-button"
              onClick={() => onNavigate("Datasets")}
            >
              Upload Dataset
            </button>
          </div>
        </div>
      </div>
    </>
  );
}

interface StatCardProps {
  title: string;
  value: string;
  description: string;
  icon: React.ReactNode;
  color: string;
}

function StatCard({
  title,
  value,
  description,
  icon,
  color,
}: StatCardProps) {
  return (
    <div className="stat-card">
      <div className="stat-card-top">
        <span className="stat-title">{title}</span>
        <div className={`stat-icon ${color}`}>{icon}</div>
      </div>

      <div className="stat-value">{value}</div>

      <div className="stat-description">{description}</div>
    </div>
  );
}

interface QuickActionProps {
  icon: React.ReactNode;
  title: string;
  description: string;
  onClick: () => void;
}

function QuickAction({
  icon,
  title,
  description,
  onClick,
}: QuickActionProps) {
  return (
    <button className="quick-action" onClick={onClick}>
      <div className="quick-action-icon">{icon}</div>

      <div className="quick-action-content">
        <strong>{title}</strong>
        <span>{description}</span>
      </div>

      <span className="quick-action-arrow">→</span>
    </button>
  );
}

interface SectionPageProps {
  page: Page;
  organization: Organization | null;
}

function SectionPage({ page, organization }: SectionPageProps) {
  const pageDetails: Record<
    Exclude<Page, "Overview">,
    {
      icon: React.ReactNode;
      title: string;
      description: string;
      emptyTitle: string;
      emptyDescription: string;
    }
  > = {
    Datasets: {
      icon: <Database size={28} />,
      title: "Datasets",
      description:
        "Upload, manage, and explore your organization's datasets.",
      emptyTitle: "No datasets uploaded",
      emptyDescription:
        "Upload a CSV or Excel file to begin profiling and analyzing your data.",
    },

    "Data Cleaning": {
      icon: <WandSparkles size={28} />,
      title: "Data Cleaning",
      description:
        "Review AI-generated cleaning recommendations and approve changes.",
      emptyTitle: "No cleaning recommendations",
      emptyDescription:
        "Upload and profile a dataset to discover data quality issues and cleaning suggestions.",
    },

    Analytics: {
      icon: <BarChart3 size={28} />,
      title: "Analytics",
      description:
        "Explore your data through metrics, aggregations, and visualizations.",
      emptyTitle: "Analytics will appear here",
      emptyDescription:
        "Once you upload a dataset, you can start exploring trends and metrics.",
    },

    Dashboards: {
      icon: <FileSpreadsheet size={28} />,
      title: "Dashboards",
      description:
        "Build and manage interactive dashboards for your business data.",
      emptyTitle: "No dashboards created",
      emptyDescription:
        "Create a dashboard to organize your charts and analytics in one place.",
    },

    "Business Insights": {
      icon: <BrainCircuit size={28} />,
      title: "Business Insights",
      description:
        "Investigate business questions and discover data-backed insights.",
      emptyTitle: "Ready to discover insights?",
      emptyDescription:
        "Start with a dataset and a business question to explore trends, contributing factors, and possible explanations.",
    },
  };

  if (page === "Overview") {
    return null;
  }

  const details = pageDetails[page];

  return (
    <div className="section-page">
      <div className="page-heading">
        <div>
          <h1>{details.title}</h1>
          <p>{details.description}</p>
        </div>
      </div>

      <div className="content-card section-empty-card">
        <div className="empty-state">
          <div className="empty-state-icon">
            {details.icon}
          </div>

          <h3>{details.emptyTitle}</h3>

          <p>{details.emptyDescription}</p>

          <span className="workspace-context">
            Workspace: {organization?.name ?? "Not selected"}
          </span>
        </div>
      </div>
    </div>
  );
}

export default App;
