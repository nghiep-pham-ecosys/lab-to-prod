// Preload (node --import) that moves the clock to 08:10 Asia/Ho_Chi_Minh, the hour of the daily build, on BUILD_DAY.
// Only check-dist.mjs uses it, to build the site as it will be on a later day.
const day = process.env.BUILD_DAY;
if (day) {
  const Real = Date;
  const offset = Real.parse(`${day}T08:10:00+07:00`) - Real.now();
  globalThis.Date = class extends Real {
    constructor(...args) {
      if (args.length > 0) super(...args);
      else super(Real.now() + offset);
    }

    static now() { return Real.now() + offset; }
  };
}
