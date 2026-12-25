/** Logo of an application, in its own colours (the top bar takes that colour when the module is open). */
export function AppLogo({ name, className = "size-14" }: { name: string; className?: string; bare?: boolean }) {
  // eslint-disable-next-line @next/next/no-img-element
  return <img src={`/app-icons/${name}.webp`} alt="" className={`${className} shrink-0 rounded-[22%]`} />;
}
