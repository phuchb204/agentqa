import { useRef } from "react";

export function useSubmissionLock() {
  const lock = useRef({ pending: false, startedAt: -Infinity });
  return {
    acquire() {
      const now = Date.now();
      if (lock.current.pending || now - lock.current.startedAt < 300) return false;
      lock.current = { pending: true, startedAt: now };
      return true;
    },
    release() {
      lock.current.pending = false;
    },
  };
}
