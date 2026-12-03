import React, { Suspense } from "react";
import StudioWorkspace from "../../components/studio/StudioWorkspace";

export default function StudioPage() {
  return (
    <Suspense fallback={<div style={{ padding: 32 }}>Loading Architectural Studio…</div>}>
      <StudioWorkspace />
    </Suspense>
  );
}
