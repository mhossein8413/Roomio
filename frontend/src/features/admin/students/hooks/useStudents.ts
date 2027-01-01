
"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { studentsApi } from "../api/studentsApi";
import type {
  AccommodationStatus,
  BackendStudent,
  Student,
  StudentFormValues,
  StudentGender,
  StudentStatus,
} from "../types/student.types";

const mapStudent = (item: BackendStudent): Student => ({
  id: String(item.id),
  studentNumber: item.studentNumber,
  firstName: item.firstName,
  lastName: item.lastName,
  email: item.email ?? "",
  phone: item.phone ?? "",
  gender: item.gender,
  major: item.major ?? "",
  degree: item.degree ?? "",
  entryYear: item.entryYear,
  status: item.status,
  accommodationStatus: item.accommodationStatus,
  createdAt: item.createdAt,
});

export function useStudents() {
  const [students, setStudents] = useState<Student[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState<StudentStatus | "all">("all");
  const [accommodationFilter, setAccommodationFilter] =
    useState<AccommodationStatus | "all">("all");
  const [genderFilter, setGenderFilter] = useState<StudentGender | "all">("all");

  const [page, setPage] = useState(1);
  const pageSize = 10;

  const [totalCount, setTotalCount] = useState(0);
  const [totalPages, setTotalPages] = useState(1);
  const [nextPage, setNextPage] = useState<number | null>(null);
  const [previousPage, setPreviousPage] = useState<number | null>(null);

  // دریافت اطلاعات از API
  const loadStudents = useCallback(async () => {
    setLoading(true);
    setError(null);

    try {
      const response = await studentsApi.list({
        page,
        pageSize,
        search,
        status: statusFilter,
        accommodationStatus: accommodationFilter,
        gender: genderFilter,
      });

      setStudents(response.students.map(mapStudent));
      setTotalCount(response.count);
      setTotalPages(response.totalPages);
      setNextPage(response.nextPage);
      setPreviousPage(response.previousPage);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "دریافت لیست دانشجویان ناموفق بود."
      );
    } finally {
      setLoading(false);
    }
  }, [
    page,
    pageSize,
    search,
    statusFilter,
    accommodationFilter,
    genderFilter,
  ]);

  // دریافت اطلاعات هنگام تغییر فیلترها یا صفحه
  useEffect(() => {
    let cancelled = false;

    const fetchStudents = async () => {
      try {
        const response = await studentsApi.list({
          page,
          pageSize,
          search,
          status: statusFilter,
          accommodationStatus: accommodationFilter,
          gender: genderFilter,
        });

        if (cancelled) return;

        setStudents(response.students.map(mapStudent));
        setTotalCount(response.count);
        setTotalPages(response.totalPages);
        setNextPage(response.nextPage);
        setPreviousPage(response.previousPage);
        setError(null);
      } catch (err) {
        if (cancelled) return;

        setError(
          err instanceof Error
            ? err.message
            : "دریافت لیست دانشجویان ناموفق بود."
        );
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    };

    void fetchStudents();

    return () => {
      cancelled = true;
    };
  }, [
    page,
    pageSize,
    search,
    statusFilter,
    accommodationFilter,
    genderFilter,
  ]);

  const refresh = useCallback(() => {
    return loadStudents();
  }, [loadStudents]);

  // افزودن دانشجو
  const addStudent = useCallback(
    async (values: StudentFormValues) => {
      setSaving(true);

      try {
        await studentsApi.create({
          firstName: values.firstName,
          lastName: values.lastName,
          studentNumber: values.studentNumber,
          nationalId: values.nationalId,
          phone: values.phone,
          email: values.email,
          gender: values.gender,
          major: values.major,
          degree: values.degree,
          entryYear: values.entryYear,
          status: values.status,
        });

        if (page !== 1) {
          setPage(1);
        } else {
          await loadStudents();
        }
      } finally {
        setSaving(false);
      }
    },
    [page, loadStudents]
  );

  // ویرایش دانشجو
  const updateStudent = useCallback(
    async (studentId: string, values: StudentFormValues) => {
      setSaving(true);

      try {
        await studentsApi.update(studentId, {
          firstName: values.firstName,
          lastName: values.lastName,
          studentNumber: values.studentNumber,
          phone: values.phone,
          email: values.email,
          major: values.major,
          degree: values.degree,
          entryYear: values.entryYear,
          status: values.status,
        });

        await loadStudents();
      } finally {
        setSaving(false);
      }
    },
    [loadStudents]
  );

  // مسدود کردن دانشجو
  const blockStudent = useCallback(
    async (studentId: string) => {
      try {
        await studentsApi.block(studentId);
        await loadStudents();
      } catch (err) {
        setError(err instanceof Error ? err.message : "تغییر وضعیت دانشجو ناموفق بود.");
      }
    },
    [loadStudents]
  );

  // رفع مسدودیت دانشجو
  const unblockStudent = useCallback(
    async (studentId: string) => {
      try {
        await studentsApi.unblock(studentId);
        await loadStudents();
      } catch (err) {
        setError(err instanceof Error ? err.message : "تغییر وضعیت دانشجو ناموفق بود.");
      }
    },
    [loadStudents]
  );

  // حذف دانشجو
  const deleteStudent = useCallback(
    async (studentId: string) => {
      await studentsApi.remove(studentId);
      await loadStudents();
    },
    [loadStudents]
  );

  // آمار دانشجویان
  const stats = useMemo(
    () => ({
      total: totalCount,
      active: students.filter((s) => s.status === "active").length,
      accommodated: students.filter(
        (s) => s.accommodationStatus === "accommodated"
      ).length,
      waiting: students.filter(
        (s) => s.accommodationStatus === "waiting"
      ).length,
    }),
    [students, totalCount]
  );

  return {
    students,
    filteredStudents: students,
    stats,

    loading,
    saving,
    error,

    refresh,

    search,
    setSearch: (value: string) => {
      setPage(1);
      setSearch(value);
    },

    statusFilter,
    setStatusFilter: (value: StudentStatus | "all") => {
      setPage(1);
      setStatusFilter(value);
    },

    accommodationFilter,
    setAccommodationFilter: (value: AccommodationStatus | "all") => {
      setPage(1);
      setAccommodationFilter(value);
    },

    genderFilter,
    setGenderFilter: (value: StudentGender | "all") => {
      setPage(1);
      setGenderFilter(value);
    },

    page,
    pageSize,
    totalCount,
    totalPages,
    nextPage,
    previousPage,

    goToPage: (value: number) => {
      setPage(Math.min(Math.max(value, 1), totalPages));
    },

    goToNextPage: () => {
      if (nextPage !== null) {
        setPage(nextPage);
      }
    },

    goToPreviousPage: () => {
      if (previousPage !== null) {
        setPage(previousPage);
      }
    },

    addStudent,
    updateStudent,
    blockStudent,
    unblockStudent,
    deleteStudent,
  };
}
