import {
  LayoutDashboard,
  UserRound,
  Search,
  BedDouble,
  MessageSquare,
  Star,
  ArrowLeftRight,
  RobotArm,
  Building2,
  Users,
  ClipboardList,
  ClipboardCheck,
  type LucideIcon,
} from "lucide-react";

export interface SidebarItemType {
  title: string;
  href: string;
  icon: LucideIcon;
}

export interface SidebarGroupType {
  title: string;
  items: SidebarItemType[];
}

export const studentSidebarItems: SidebarGroupType[] = [
  {
    title: "منوی اصلی",
    items: [
      { title: "داشبورد", href: "/dashboard", icon: LayoutDashboard },
      { title: "پروفایل من", href: "/profile", icon: UserRound },
      { title: "جستجو و انتخاب اتاق", href: "/rooms", icon: Search },
      { title: "بخش هوشمند", href: "/ai", icon: RobotArm },
      { title: "اتاق و تخت من", href: "/current-room", icon: BedDouble },
    ],
  },
  {
    title: "ارتباطات",
    items: [
      { title: "گفتگوی اتاق", href: "/chat", icon: MessageSquare },
      { title: "نظرات و امتیازها", href: "/reviews", icon: Star },
    ],
  },
  {
    title: "درخواست‌ها",
    items: [
      {
        title: "درخواست جابه‌جایی",
        href: "/requests",
        icon: ArrowLeftRight,
      },
    ],
  },
];

export const adminSidebarItems: SidebarGroupType[] = [
  {
    title: "مدیریت سامانه",
    items: [
      {
        title: "داشبورد",
        href: "/admin/dashboard",
        icon: LayoutDashboard,
      },
      {
        title: "ساختمان‌ها و اتاق‌ها",
        href: "/admin/buildings",
        icon: Building2,
      },
      {
        title: "دانشجویان",
        href: "/admin/students",
        icon: Users,
      },
    ],
  },
  {
    title: "رسیدگی و نظارت",
    items: [
      {
        title: "درخواست‌های جابه‌جایی",
        href: "/admin/transfers",
        icon: ClipboardList,
      },
      {
        title: "درخواست‌های رزرو",
        href: "/admin/reservations",
        icon: ClipboardCheck,
      },
      {
        title: "مدیریت نظرات",
        href: "/admin/reviews",
        icon: Star,
      },
    ],
  },{
    title:"شخصی",
    items:[
      {
  title: "پروفایل من",
  href: "/admin/profile",
  icon: UserRound,
},
    ]
  }
];
