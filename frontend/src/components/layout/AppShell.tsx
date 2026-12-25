import { useState } from "react";
import { DashboardSidebar } from "../dashboard/DashboardSidebar";
import { DashboardHeader } from "../dashboard/DashboardHeader";
import type { DashboardNotification } from "../../types/api";

interface AppShellProps {
  children: React.ReactNode;
  notifications?: DashboardNotification[];
}

export function AppShell({ children, notifications = [] }: AppShellProps) {
  const [mobileOpen, setMobileOpen] = useState(false);

  return (
    <div className="flex h-dvh w-full overflow-hidden bg-[#F7FAFE]">
      {/* Desktop sidebar */}
      <aside className="hidden w-[236px] shrink-0 lg:block">
        <DashboardSidebar />
      </aside>

      {/* Mobile drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-40 flex lg:hidden">
          <div
            className="fixed inset-0 bg-slate-900/35"
            onClick={() => setMobileOpen(false)}
            aria-hidden="true"
          />
          <aside className="relative z-50 w-[256px] max-w-[82vw]">
            <DashboardSidebar onCloseMobile={() => setMobileOpen(false)} />
          </aside>
        </div>
      )}

      {/* Main workspace column */}
      <div className="flex min-w-0 flex-1 flex-col">
        <DashboardHeader
          onOpenMobileMenu={() => setMobileOpen(true)}
          notifications={notifications}
        />
        <main className="min-h-0 flex-1 overflow-hidden">{children}</main>
      </div>
    </div>
  );
}
