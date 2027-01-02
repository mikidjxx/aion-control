"use strict";
/* AION MP4 muxer vendorizzato (originale, niente CDN/dipendenze).
   Muxa sample H.264 in formato AVCC (output WebCodecs VideoEncoder con
   avc:{format:"avc"}) + avcC da decoderConfig.description, in MP4 faststart
   (moov prima di mdat), singolo chunk. Usabile in browser e Node (test). */
(function (root) {
  const u8 = (...a) => new Uint8Array(a.flatMap(x => typeof x === "number" ? [x] : [...x]));
  const u16 = n => [(n >> 8) & 255, n & 255];
  const u32 = n => [(n >>> 24) & 255, (n >>> 16) & 255, (n >>> 8) & 255, n & 255];
  const str = s => [...s].map(c => c.charCodeAt(0));
  function box(type, ...payload) {
    const body = u8(...payload);
    return u8(u32(body.length + 8), str(type), body);
  }
  const full = (type, version, flags, ...p) =>
    box(type, [version, (flags >> 16) & 255, (flags >> 8) & 255, flags & 255], ...p);

  function muxMp4({ width, height, fps = 30, avcC, samples }) {
    if (!samples?.length) throw new Error("no samples");
    if (!avcC?.length) throw new Error("avcC required (decoderConfig.description)");
    const timescale = 90000;
    const dur = samples.map(s => Math.max(1, Math.round((s.durationUs ?? 1e6 / fps) * timescale / 1e6)));
    const totalDur = dur.reduce((a, b) => a + b, 0);
    const ftyp = box("ftyp", str("isom"), u32(512), str("isom"), str("iso2"), str("avc1"), str("mp41"));
    const mvhd = full("mvhd", 0, 0, u32(0), u32(0), u32(timescale), u32(totalDur),
      u32(0x00010000), u16(0x0100), u16(0), u32(0), u32(0),
      u32(0x00010000), u32(0), u32(0), u32(0), u32(0x00010000), u32(0), u32(0), u32(0), u32(0x40000000),
      u32(0), u32(0), u32(0), u32(0), u32(0), u32(0), u32(2));
    const tkhd = full("tkhd", 0, 3, u32(0), u32(0), u32(1), u32(0), u32(totalDur),
      u32(0), u32(0), u16(0), u16(0), u16(0), u16(0),
      u32(0x00010000), u32(0), u32(0), u32(0), u32(0x00010000), u32(0), u32(0), u32(0), u32(0x40000000),
      u32(width << 16), u32(height << 16));
    const mdhd = full("mdhd", 0, 0, u32(0), u32(0), u32(timescale), u32(totalDur), u16(0x55c4), u16(0));
    const hdlr = full("hdlr", 0, 0, u32(0), str("vide"), u32(0), u32(0), u32(0), str("AION Runner\0"));
    const vmhd = full("vmhd", 0, 1, u16(0), u16(0), u16(0), u16(0));
    const dref = full("dref", 0, 0, u32(1), full("url ", 0, 1));
    const dinf = box("dinf", dref);
    const avc1 = box("avc1", new Uint8Array(6), u16(1), u16(0), u16(0), u32(0), u32(0), u32(0),
      u16(width), u16(height), u32(0x00480000), u32(0x00480000), u32(0), u16(1),
      new Uint8Array(32), u16(0x0018), u16(0xffff), box("avcC", avcC));
    const stsd = full("stsd", 0, 0, u32(1), avc1);
    // stts: run-length sulle durate
    const runs = []; for (const d of dur) { const r = runs[runs.length - 1]; r && r[1] === d ? r[0]++ : runs.push([1, d]); }
    const stts = full("stts", 0, 0, u32(runs.length), ...runs.flatMap(r => [...u32(r[0]), ...u32(r[1])]));
    const keys = samples.map((s, i) => s.keyframe ? i + 1 : 0).filter(Boolean);
    const stss = keys.length ? full("stss", 0, 0, u32(keys.length), ...keys.flatMap(k => u32(k))) : new Uint8Array(0);
    const stsc = full("stsc", 0, 0, u32(1), u32(1), u32(samples.length), u32(1));
    const stsz = full("stsz", 0, 0, u32(0), u32(samples.length), ...samples.flatMap(s => u32(s.data.length)));
    const makeStbl = chunkOffset => box("stbl", stsd, stts, stss, stsc, stsz,
      full("stco", 0, 0, u32(1), u32(chunkOffset)));
    const makeMoov = chunkOffset => box("moov", mvhd,
      box("trak", tkhd, box("mdia", mdhd, hdlr, box("minf", vmhd, dinf, makeStbl(chunkOffset)))));
    const mdatHeader = 8;
    const moovLen = makeMoov(0).length;
    const chunkOffset = ftyp.length + moovLen + mdatHeader;
    const moov = makeMoov(chunkOffset);
    const mdat = box("mdat", ...samples.map(s => s.data));
    return u8(ftyp, moov, mdat); // faststart
  }
  root.AionMp4Muxer = { muxMp4 };
  if (typeof module !== "undefined") module.exports = { muxMp4 };
})(typeof globalThis !== "undefined" ? globalThis : this);
