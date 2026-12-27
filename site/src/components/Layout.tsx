import { useEffect, type ReactNode } from "react";
import { Link, NavLink, useLocation } from "react-router-dom";
import { REPO, VERSION } from "../data/site";
import { Button } from "./Button";
import { Mark } from "./icons";
import { ThemeToggle } from "./ThemeToggle";

export type ScrollState = { scroll?: string } | null;

/** A link to a page that also scrolls to one of its sections. */
export function GoTo({ to, section, children, className }: { to: string; section: string; children: ReactNode; className?: string }) {
  return <Link to={to} state={{ scroll: section }} className={className}>{children}</Link>;
}

function useScrollOnNavigate() {
  const { pathname, state } = useLocation();
  const target = (state as ScrollState)?.scroll;
  useEffect(() => {
    if (!target) { window.scrollTo(0, 0); return; }
    const t = setTimeout(() => document.getElementById(target)?.scrollIntoView({ behavior: "smooth" }), 60);
    return () => clearTimeout(t);
  }, [pathname, target]);
}

const link = "text-sm font-medium text-ink-2 no-underline transition-colors duration-200 hover:text-ink";

function Banner() {
  return (
    <div className="bg-accent text-accent-ink">
      <div className="wrap flex min-h-10 flex-wrap items-center justify-center gap-x-3 py-2 text-center text-sm">
        <span>Worshiply {VERSION} is out.</span>
        <GoTo to="/download" section="releases" className="font-semibold text-accent-ink underline underline-offset-4">See what is new</GoTo>
      </div>
    </div>
  );
}

function Nav() {
  const active = ({ isActive }: { isActive: boolean }) => `${link} ${isActive ? "!text-ink" : ""}`;
  return (
    <header className="sticky top-0 z-[300] border-b border-rule bg-paper/85 backdrop-blur-[14px]">
      <div className="wrap flex min-h-[68px] items-center justify-between gap-6">
        <Link to="/" aria-label="Worshiply home" className="inline-flex items-center gap-3 text-[1.375rem] font-bold tracking-[-0.03em] no-underline">
          <Mark /> Worshiply
        </Link>
        <nav aria-label="Main" className="flex items-center gap-8">
          <ul className="m-0 flex list-none items-center gap-7 p-0">
            <li className="hidden md:block"><GoTo to="/" section="features" className={link}>Features</GoTo></li>
            <li className="hidden md:block"><NavLink to="/quick-start" className={active}>Quick start</NavLink></li>
            <li className="hidden lg:block"><NavLink to="/ai-assistant" className={active}>AI Assistant</NavLink></li>
            <li className="hidden md:block"><NavLink to="/requirements" className={active}>Requirements</NavLink></li>
            <li className="hidden md:block"><NavLink to="/support" className={active}>Support</NavLink></li>
          </ul>
          <ThemeToggle />
          <Button to="/download" small>Download</Button>
        </nav>
      </div>
    </header>
  );
}

const colHead = "mb-3 text-sm font-medium text-muted";
const colLink = "text-sm text-ink-2 no-underline hover:text-ink hover:underline";

function Footer() {
  return (
    <footer className="border-t border-rule pb-10 pt-24">
      <div className="wrap grid grid-cols-2 gap-8 md:grid-cols-[5fr_2fr_2fr_2fr]">
        <div className="col-span-2 md:col-span-1">
          <Link to="/" className="mb-4 inline-flex items-center gap-3 text-[1.375rem] font-bold tracking-[-0.03em] no-underline"><Mark /> Worshiply</Link>
          <p className="text-sm text-muted">Lyrics and media on the projector, built for churches everywhere. Free for Windows, Mac and Linux.</p>
        </div>
        <div>
          <h4 className={colHead}>Product</h4>
          <ul className="m-0 grid list-none gap-2 p-0">
            <li><GoTo to="/" section="features" className={colLink}>Features</GoTo></li>
            <li><Link to="/download" className={colLink}>Download</Link></li>
            <li><Link to="/requirements" className={colLink}>Requirements</Link></li>
            <li><GoTo to="/download" section="releases" className={colLink}>What is new</GoTo></li>
          </ul>
        </div>
        <div>
          <h4 className={colHead}>Learn</h4>
          <ul className="m-0 grid list-none gap-2 p-0">
            <li><Link to="/quick-start" className={colLink}>Quick start</Link></li>
            <li><Link to="/ai-assistant" className={colLink}>AI Assistant</Link></li>
            <li><Link to="/support" className={colLink}>Support</Link></li>
          </ul>
        </div>
        <div>
          <h4 className={colHead}>Project</h4>
          <ul className="m-0 grid list-none gap-2 p-0">
            <li><a href={REPO} className={colLink}>Source on GitHub</a></li>
            <li><a href={`${REPO}/issues`} className={colLink}>Report a problem</a></li>
            <li><a href={`${REPO}/releases`} className={colLink}>All releases</a></li>
          </ul>
        </div>
      </div>
    </footer>
  );
}

export function Layout({ children }: { children: ReactNode }) {
  useScrollOnNavigate();
  return (
    <>
      <a href="#main" className="absolute -top-24 left-4 z-[500] rounded-full bg-accent px-4 py-2 text-accent-ink focus:top-4">Skip to content</a>
      <Banner />
      <Nav />
      <main id="main">{children}</main>
      <Footer />
    </>
  );
}
