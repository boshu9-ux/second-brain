"""
LED array scheduler.

One long-lived background thread (the scheduler) owns ALL hardware I/O.
Request handlers -- running on any number of other threads -- never sleep and
never touch the hardware. Each one just translates its request into a series of
timestamped on/off events and drops them onto a shared heap, then returns.

That inversion is the whole trick: a request that blinks an LED for 60 seconds
costs nothing while it "waits", because nothing is waiting. The events sit in
the heap until their fire time comes up.
"""

import heapq
import itertools
import threading
import time


# --- Hardware layer (stub) -------------------------------------------------
# Replace set_led() with your real device write. Keep it fast. If a single
# write blocks for milliseconds, don't call it inline here -- hand the writes
# to a thread pool / async queue so the scheduler loop never stalls (see notes
# at the bottom).

def set_led(index, on):
    ts = time.time()
    stamp = f"{time.strftime('%H:%M:%S', time.localtime(ts))}.{int(ts * 1000) % 1000:03d}"
    print(f"[{stamp}] LED {index:>4} -> {'ON ' if on else 'off'}")


# --- Scheduler -------------------------------------------------------------

class LedScheduler:
    def __init__(self, tick=0.03):
        self.tick = tick                # how often the loop wakes, in seconds
        self._heap = []                 # entries: (fire_at, seq, led, want_on)
        self._seq = itertools.count()   # unique FIFO tiebreaker for equal times
        self._state = {}                # led -> last bool we actually sent
        self._lock = threading.Lock()   # guards _heap only
        self._running = False
        self._thread = None

    # Called from ANY request thread. Fast, non-blocking: it just expands the
    # request into events and pushes them. Times are in milliseconds.
    def submit(self, led, t_on_ms, t_off_ms, duration_ms):
        period = t_on_ms + t_off_ms
        if period <= 0:
            return

        now = time.time()
        events = []
        elapsed = 0.0
        while elapsed < duration_ms:
            on_at = now + elapsed / 1000.0
            off_at = now + min(elapsed + t_on_ms, duration_ms) / 1000.0
            events.append((on_at, led, True))
            events.append((off_at, led, False))
            elapsed += period

        # One short critical section to merge this request into the shared heap.
        with self._lock:
            for fire_at, l, want_on in events:
                heapq.heappush(self._heap, (fire_at, next(self._seq), l, want_on))

    def start(self):
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self):
        self._running = False
        if self._thread:
            self._thread.join()

    def _run(self):
        while self._running:
            now = time.time()

            # Pull everything that's due UNDER the lock, then release it before
            # doing any I/O -- so a slow hardware write never blocks submitters.
            due = []
            with self._lock:
                while self._heap and self._heap[0][0] <= now:
                    _, _, led, want_on = heapq.heappop(self._heap)
                    due.append((led, want_on))

            # Apply outside the lock. Only hit the hardware when the state
            # actually changes -- this dedups redundant events AND is the
            # collision rule: when two requests touch the same LED, whichever
            # event lands later in time (FIFO on ties) wins.
            for led, want_on in due:
                if self._state.get(led) != want_on:
                    self._state[led] = want_on
                    set_led(led, want_on)

            time.sleep(self.tick)


# --- Demo: concurrent requests, including a collision on one LED -----------

if __name__ == "__main__":
    sched = LedScheduler(tick=0.03)
    sched.start()

    def fire(led, t_on, t_off, duration, after=0.0):
        """Stand-in for a request handler arriving on its own thread."""
        time.sleep(after)
        sched.submit(led, t_on, t_off, duration)

    handlers = [
        threading.Thread(target=fire, args=(42, 300, 500, 3000)),
        threading.Thread(target=fire, args=(7, 150, 150, 2000)),
        # Arrives 1s late and overlaps LED 42 -> collision on the same diode.
        threading.Thread(target=fire, args=(42, 200, 200, 2000, 1.0)),
    ]
    for h in handlers:
        h.start()

    time.sleep(4)      # let the cycles play out
    sched.stop()
    print("done")
