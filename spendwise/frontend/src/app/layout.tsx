import type { Metadata } from "next";
import "./styles.css";

export const metadata: Metadata = {
  title: "Spendwise — know where it goes",
  description: "A thoughtful, private view of your personal spending.",
};

/** Shared page frame and document metadata for the Spendwise interface. */
export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
