import React from "react";
import { landingAsset } from "./assets";

/** The recorded walkthrough. It stands in for the live workstations, which are no longer deployed. */
export function Demo() {
  return (
    <section id="demo" className="fde-demo" aria-labelledby="fde-demo-title">
      <div className="fde-demo-head" data-reveal>
        <h2 id="fde-demo-title" className="fde-h2">
          One case, up to the second signature.
        </h2>
        <p className="fde-note">
          Twenty-two accounts share one login point, and $7,800 is waiting to leave. The recording follows the case from the map to
          the evidence, the draft report and a freeze request, which then waits for a second person to approve it.
        </p>
      </div>
      <figure className="fde-demo-figure" data-reveal>
        <video
          controls
          playsInline
          preload="none"
          width={1280}
          height={720}
          poster={landingAsset("demo/poster.webp")}
          aria-label="EIOS demo, 4 minutes 11 seconds, narrated"
        >
          <source src={landingAsset("demo/eios-demo.mp4")} type="video/mp4" />
          <track kind="captions" srcLang="en" label="English" src={landingAsset("demo/eios-demo.en.vtt")} />
        </video>
        <figcaption className="fde-viz-cap">
          4 min 11 s, narrated, with captions. Recorded in October 2026 on the running system; waits are sped up where marked. Client data
          is synthetic.
        </figcaption>
      </figure>
    </section>
  );
}
