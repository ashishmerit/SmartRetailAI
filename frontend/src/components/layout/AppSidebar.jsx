import {
  BarChart3,
  Boxes,
  ClipboardList,
  LayoutDashboard,
  ScanFace,
  Settings,
  ShoppingBasket,
  Star,
  UserPlus,
  Users,
} from "lucide-react"
import { Link, NavLink } from "react-router-dom"

import {
  Sidebar,
  SidebarContent,
  SidebarFooter,
  SidebarGroup,
  SidebarGroupContent,
  SidebarGroupLabel,
  SidebarHeader,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
} from "@/components/ui/sidebar"

const navigation = [
  {
    label: "Overview",
    items: [
      {
        title: "Dashboard",
        url: "/admin/dashboard",
        icon: LayoutDashboard,
      },
    ],
  },
  {
    label: "Store operations",
    items: [
      {
        title: "Catalog & Inventory",
        url: "/admin/catalog",
        icon: Boxes,
      },
    ],
  },
  {
    label: "Customer",
    items: [
      {
        title: "Customers",
        url: "/admin/customers",
        icon: Users,
      },
      {
        title: "Enrollment",
        url: "/enrollment",
        icon: UserPlus,
      },
      {
        title: "Face Recognition",
        url: "/recognition",
        icon: ScanFace,
      },
      {
        title: "Visits",
        url: "/visits",
        icon: ClipboardList,
      },
    ],
  },
  {
    label: "AI & Intelligence",
    items: [
      {
        title: "Product Recognition",
        url: "/products",
        icon: ShoppingBasket,
      },
      {
        title: "Reviews & Sentiment",
        url: "/reviews",
        icon: Star,
      },
    ],
  },
  {
    label: "Insights",
    items: [
      {
        title: "Analytics",
        url: "/analytics",
        icon: BarChart3,
      },
    ],
  },
]

export function AppSidebar() {
  return (
    <Sidebar collapsible="icon">
      {/* Brand */}
      <SidebarHeader className="border-b">
        <SidebarMenu>
          <SidebarMenuItem>
            <SidebarMenuButton
              size="lg"
              className="flex items-center gap-3 hover:bg-transparent"
            >
              <div className="flex size-8 shrink-0 items-center justify-center rounded-lg bg-primary text-primary-foreground">
                <span className="text-sm font-semibold">S</span>
              </div>

              <div className="min-w-0 flex-1 text-left leading-tight">
                <span className="block truncate text-sm font-semibold">
                  SmartRetailAI
                </span>

                <span className="block truncate text-xs text-muted-foreground">
                  Retail Intelligence
                </span>
              </div>
            </SidebarMenuButton>
          </SidebarMenuItem>
        </SidebarMenu>
      </SidebarHeader>

      {/* Navigation */}
      <SidebarContent className="py-3">
        {navigation.map((group) => (
          <SidebarGroup key={group.label} className="px-2 py-2">
            <SidebarGroupLabel className="px-2 text-xs font-medium">
              {group.label}
            </SidebarGroupLabel>

            <SidebarGroupContent>
              <SidebarMenu className="gap-1">
                {group.items.map((item) => {
                  const Icon = item.icon

                  return (
                    <SidebarMenuItem key={item.title}>
                      <SidebarMenuButton
                        asChild
                        tooltip={item.title}
                        className="flex h-9 w-full items-center gap-3 px-3"
                      >
                        <NavLink
                          to={item.url}
                          end={item.url === "/admin/dashboard"}
                          className={({ isActive }) => isActive ? "bg-sidebar-accent font-medium text-sidebar-accent-foreground" : undefined}
                        >
                          <Icon className="size-4 shrink-0" />
                          <span className="truncate">
                            {item.title}
                          </span>
                        </NavLink>
                      </SidebarMenuButton>
                    </SidebarMenuItem>
                  )
                })}
              </SidebarMenu>
            </SidebarGroupContent>
          </SidebarGroup>
        ))}
      </SidebarContent>

      {/* Footer */}
      <SidebarFooter className="border-t p-2">
        <SidebarMenu>
          <SidebarMenuItem>
            <SidebarMenuButton
              asChild
              tooltip="Settings"
              className="flex h-9 items-center gap-3 px-3"
            >
              <Link to="/settings">
                <Settings className="size-4 shrink-0" />
                <span>Settings</span>
              </Link>
            </SidebarMenuButton>
          </SidebarMenuItem>
        </SidebarMenu>
      </SidebarFooter>
    </Sidebar>
  )
}
