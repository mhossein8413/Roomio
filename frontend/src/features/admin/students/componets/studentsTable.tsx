import { Eye, Pencil, Ban, CheckCircle2 } from "lucide-react";
import type { Student } from "../types/student.types";
import StudentStatusBadge from "./studentStatusBadge";

interface Props {
  students: Student[];
  onView: (student: Student) => void;
  onEdit: (student: Student) => void;
  onBlock: (student: Student) => void;
  onUnblock: (student: Student) => void;
}

export default function StudentsTable({ students, onView, onEdit, onBlock, onUnblock }: Props) {
  if (!students.length) return <div className="p-12 text-center"><p className="font-semibold text-foreground">دانشجویی پیدا نشد</p><p className="mt-2 text-sm text-muted-foreground">عبارت جستجو یا فیلترهای انتخابی را تغییر دهید.</p></div>;

  return (
    <div className="overflow-x-auto">
      <table className="w-full min-w-[850px] text-right">
        <thead className="bg-card-secondary"><tr className="text-xs text-muted-foreground">
          <th className="px-5 py-4 font-medium">دانشجو</th><th className="px-5 py-4 font-medium">شماره دانشجویی</th>
          <th className="px-5 py-4 font-medium">رشته تحصیلی</th><th className="px-5 py-4 font-medium">وضعیت حساب</th>
          <th className="px-5 py-4 font-medium">وضعیت اسکان</th><th className="px-5 py-4 font-medium">عملیات</th>
        </tr></thead>
        <tbody className="divide-y divide-border">
          {students.map((student) => <tr key={student.id} className="text-sm transition hover:bg-card-secondary/50">
            <td className="px-5 py-4"><div className="flex items-center gap-3">
              <div className="flex size-10 shrink-0 items-center justify-center rounded-xl bg-primary/10 font-bold text-primary">{student.firstName.charAt(0)}</div>
              <div><p className="font-semibold text-foreground">{student.firstName} {student.lastName}</p><p className="mt-1 text-xs text-muted-foreground">{student.email}</p></div>
            </div></td>
            <td className="px-5 py-4 text-foreground">{student.studentNumber}</td>
            <td className="px-5 py-4"><p className="text-foreground">{student.major || "—"}</p><p className="mt-1 text-xs text-muted-foreground">{student.degree}</p></td>
            <td className="px-5 py-4"><StudentStatusBadge status={student.status} type="student" /></td>
            <td className="px-5 py-4"><StudentStatusBadge status={student.accommodationStatus} type="accommodation" /></td>
            <td className="px-5 py-4"><div className="flex items-center gap-1">
              <button type="button" onClick={() => onView(student)} title="مشاهده" className="flex size-9 items-center justify-center rounded-lg text-muted-foreground hover:bg-primary/10 hover:text-primary"><Eye size={17} /></button>
              <button type="button" onClick={() => onEdit(student)} title="ویرایش" className="flex size-9 items-center justify-center rounded-lg text-muted-foreground hover:bg-primary/10 hover:text-primary"><Pencil size={17} /></button>
              {student.status === "suspended"
                ? <button type="button" onClick={() => onUnblock(student)} title="رفع مسدودی" className="flex size-9 items-center justify-center rounded-lg text-emerald-600 hover:bg-emerald-500/10"><CheckCircle2 size={17} /></button>
                : <button type="button" onClick={() => onBlock(student)} title="مسدود کردن" className="flex size-9 items-center justify-center rounded-lg text-red-500 hover:bg-red-500/10"><Ban size={17} /></button>}
            </div></td>
          </tr>)}
        </tbody>
      </table>
    </div>
  );
}
