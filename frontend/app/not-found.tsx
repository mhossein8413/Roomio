import NotFound from "@/src/components/ui/notFound";

export default function NotFoundPage() {
  return (
    <NotFound
      backHref="/dashboard"
      backLabel="بازگشت به داشبورد"
    />
  );
}