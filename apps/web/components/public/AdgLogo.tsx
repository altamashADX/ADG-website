import Image from "next/image";

interface AdgLogoProps {
  className?: string;
  priority?: boolean;
  alt?: string;
}

export function AdgLogo({
  className = "h-8 w-auto",
  priority = false,
  alt = "AD Graphics & Company logo",
}: AdgLogoProps) {
  return (
    <Image
      src="/adg-logo.png"
      alt={alt}
      width={629}
      height={552}
      priority={priority}
      className={`object-contain ${className}`}
    />
  );
}
