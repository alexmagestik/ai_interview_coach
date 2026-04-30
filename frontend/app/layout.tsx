import "./globals.css";
import type { ReactNode } from "react";

export const metadata = {
  title: "AI Interview Coach",
  description: "Подготовка к собеседованиям с LLM + RAG"
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="ru">
      <body>{children}</body>
    </html>
  );
}
