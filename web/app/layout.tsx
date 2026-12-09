import "./globals.css";

export const metadata = { title: "Texas H-1B records review" };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <header className="topbar">
          <a href="/">Texas H-1B records review</a>
          <span>Cross-agency contradictions for human review, not findings of wrongdoing</span>
        </header>
        {children}
      </body>
    </html>
  );
}
