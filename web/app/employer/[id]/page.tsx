export default async function EmployerPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return (
    <main>
      <p><a href="/">Back to queue</a></p>
      <h1>{decodeURIComponent(id)}</h1>
      <p>Employer detail is not built yet.</p>
    </main>
  );
}
