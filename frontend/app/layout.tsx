import { ThemeProvider } from "@/src/components/providers/themeProviders";
import { Providers } from "@/src/components/providers/authProvider";
import "./globals.css";

import localFont from 'next/font/local'

const Font = localFont({
  src: [
    {
      path: '../src/assets/fontes/IranSans/IRANSansX-Regular.woff2',
      weight: '400',
      style: 'normal',
    },
    {
      path: '../src/assets/fontes/IranSans/IRANSansX-Regular.woff2',
      weight: '700',
      style: 'normal',
    },
  ],
  variable: '--font-my-custom',
  display: 'swap',
});
//
export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="fa" dir="rtl" suppressHydrationWarning className={Font.variable}>
      <body className="font-sans">
        <ThemeProvider>
          <Providers>
            {children}
          </Providers>
        </ThemeProvider>
      </body>
    </html>
  );
}