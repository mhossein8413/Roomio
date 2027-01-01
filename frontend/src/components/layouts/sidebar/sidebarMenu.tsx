
import SidebarItem from "./sidebarItem";
import {
  adminSidebarItems,
  studentSidebarItems,
} from "./sidebar.config";

interface SidebarMenuProps {
  onItemClick?: () => void;
  variant: "student" | "admin";
}

export default function SidebarMenu({
  onItemClick,
  variant ,
}: SidebarMenuProps) {
  const groups =
    variant === "admin"
      ? adminSidebarItems
      : studentSidebarItems;

  return (
    <nav className="flex flex-col gap-6">
      {groups.map((group) => (
        <div key={group.title}>
          <h3 className="mb-3 px-3 text-[11px] font-medium text-muted-foreground/70">
            {group.title}
          </h3>

          <div className="flex flex-col gap-1">
            {group.items.map((item) => (
              <SidebarItem
                key={item.href}
                item={item}
                onClick={onItemClick}
              />
            ))}
          </div>
        </div>
      ))}
    </nav>
  );
}
