"use client";

import { LoaderCircle } from "lucide-react";
import { useState } from "react";
import { useStudents } from "../hooks/useStudents";
import type { Student, StudentFormValues } from "../types/student.types";
import StudentsHeader from "./studentsHeader";
import StudentsStats from "./studentsStats";
import StudentFilters from "./studentFilters";
import StudentsTable from "./studentsTable";
import StudentFormDialog from "./studentFormDialog";

export default function StudentsPage() {
  const {
    filteredStudents,
    stats,
    loading,
    saving,
    error,
    refresh,
    search,
    setSearch,
    statusFilter,
    setStatusFilter,
    accommodationFilter,
    setAccommodationFilter,
    genderFilter,
    setGenderFilter,
    page,
    totalPages,
    totalCount,
    nextPage,
    previousPage,
    goToNextPage,
    goToPreviousPage,
    addStudent,
    updateStudent,
    blockStudent,
    unblockStudent,
  } = useStudents();

  const [selectedStudent, setSelectedStudent] = useState<Student | null>(null);
  const [dialogMode, setDialogMode] = useState<"view" | "edit" | null>(null);

  const closeDialog = () => {
    setDialogMode(null);
    setSelectedStudent(null);
  };

  const submit = async (values: StudentFormValues) => {
    if (selectedStudent) await updateStudent(selectedStudent.id, values);
    else await addStudent(values);
    closeDialog();
  };

  return (
    <div className="mx-auto w-full max-w-[1600px] space-y-6">
      <StudentsHeader
        onCreate={() => {
          setSelectedStudent(null);
          setDialogMode("edit");
        }}
      />
      <StudentsStats stats={stats} />
      <section className="overflow-hidden rounded-2xl border border-border bg-card">
        <StudentFilters
          search={search}
          statusFilter={statusFilter}
          accommodationFilter={accommodationFilter}
          genderFilter={genderFilter}
          onSearchChange={setSearch}
          onStatusChange={setStatusFilter}
          onAccommodationChange={setAccommodationFilter}
          onGenderChange={setGenderFilter}
        />
        <div className="flex items-center justify-between px-5 py-4">
          <h2 className="font-semibold text-foreground">فهرست دانشجویان</h2>
          <span className="text-xs text-muted-foreground">
            {totalCount.toLocaleString("fa-IR")} دانشجو
          </span>
        </div>
        {error && (
          <div className="mx-5 mb-4 flex items-center justify-between rounded-xl bg-red-500/10 p-3 text-sm text-red-600">
            <span>{error}</span>
            <button onClick={() => void refresh()}>تلاش مجدد</button>
          </div>
        )}
        {loading ? (
<div className="flex min-h-64 flex-col items-center justify-center gap-4 p-12">
              <LoaderCircle size={36} className="animate-spin text-primary" />

              <p className="text-sm font-medium text-foreground">
                در حال دریافت درخواست‌ها...
              </p>

              <p className="text-xs text-muted-foreground">
                لطفاً تا دریافت اطلاعات منتظر بمانید.
              </p>
            </div>
        ) : (
          <StudentsTable
            students={filteredStudents}
            onView={(s) => {
              setSelectedStudent(s);
              setDialogMode("view");
            }}
            onEdit={(s) => {
              setSelectedStudent(s);
              setDialogMode("edit");
            }}
            onBlock={(s) => void blockStudent(s.id)}
            onUnblock={(s) => void unblockStudent(s.id)}
          />
        )}
        <div className="flex items-center justify-between border-t border-border px-5 py-4 text-sm">
          <span className="text-muted-foreground">
            صفحه {page} از {totalPages}
          </span>
          <div className="flex gap-2">
            <button
              disabled={previousPage === null}
              onClick={goToPreviousPage}
              className="rounded-lg border border-border px-3 py-2 disabled:opacity-40"
            >
              قبلی
            </button>
            <button
              disabled={nextPage === null}
              onClick={goToNextPage}
              className="rounded-lg border border-border px-3 py-2 disabled:opacity-40"
            >
              بعدی
            </button>
          </div>
        </div>
      </section>
      {dialogMode === "edit" && (
        <StudentFormDialog
          key={selectedStudent?.id ?? "new-student"}
          student={selectedStudent}
          saving={saving}
          onClose={closeDialog}
          onSubmit={submit}
        />
      )}
      {dialogMode === "view" && selectedStudent && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
          <div
            dir="rtl"
            className="w-full max-w-md rounded-2xl border border-border bg-card p-6"
          >
            <h2 className="text-lg font-bold text-foreground">
              اطلاعات دانشجو
            </h2>
            <div className="mt-5 space-y-3 text-sm text-foreground">
              <p>
                نام: {selectedStudent.firstName} {selectedStudent.lastName}
              </p>
              <p>شماره دانشجویی: {selectedStudent.studentNumber}</p>
              <p>ایمیل: {selectedStudent.email}</p>
              <p>شماره تماس: {selectedStudent.phone}</p>
              <p>رشته: {selectedStudent.major}</p>
              <p>مقطع: {selectedStudent.degree}</p>
            </div>
            <button
              type="button"
              onClick={closeDialog}
              className="mt-6 h-10 w-full rounded-xl bg-primary text-sm font-medium text-white"
            >
              بستن
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
