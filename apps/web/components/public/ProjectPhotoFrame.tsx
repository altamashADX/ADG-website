import Image from "next/image";
import { InteractiveTilt3D } from "@/components/public/ScrollMotion3D";

interface ProjectPhotoFrameProps {
  src: string;
  alt: string;
  width: number;
  height: number;
  code: string;
  caption: string;
  theme?: "dark" | "light";
  priority?: boolean;
  aspectClassName?: string;
  className?: string;
}

export function ProjectPhotoFrame({
  src,
  alt,
  width,
  height,
  code,
  caption,
  theme = "dark",
  priority = false,
  aspectClassName = "aspect-[16/10]",
  className = "",
}: ProjectPhotoFrameProps) {
  const isDark = theme === "dark";
  const frameCls = isDark
    ? "border-white/15 bg-[#10100F] text-[#EFEEE9]"
    : "border-[#090909]/15 bg-[#FFFFFF] text-[#090909]";

  return (
    <InteractiveTilt3D className={className}>
      <figure className={`overflow-hidden border ${frameCls}`}>
        <div className="flex items-center justify-between border-b border-current/10 px-4 py-2">
          <span
            className={`pub-mono text-[10px] uppercase tracking-[0.18em] ${
              isDark ? "text-[#D4AF37]" : "text-[#705717]"
            }`}
          >
            {code}
          </span>
          <span className="pub-mono text-[9px] uppercase tracking-[0.15em] opacity-65">
            ADG EXECUTED WORK
          </span>
        </div>

        <div className={`relative w-full overflow-hidden bg-[#090909] ${aspectClassName}`}>
          <Image
            src={src}
            alt={alt}
            width={width}
            height={height}
            priority={priority}
            sizes="(max-width: 768px) 100vw, (max-width: 1200px) 50vw, 42vw"
            className="h-full w-full object-cover transition-transform duration-500 group-hover:scale-[1.03]"
          />
        </div>

        <figcaption className="flex flex-wrap items-center justify-between gap-2 border-t border-current/10 px-4 py-2.5">
          <span className="pub-mono text-[10px] uppercase tracking-[0.12em] opacity-85">
            {caption}
          </span>
          <span className="pub-mono text-[9px] uppercase tracking-[0.14em] opacity-55">
            KOLKATA
          </span>
        </figcaption>
      </figure>
    </InteractiveTilt3D>
  );
}
