# Multicast & Audio Device Considerations

This document collects lessons learned while working with IP multicast audio systems (particularly Valcom VIP-series devices).

## How the Application Sends Audio

Audio is streamed using FFmpeg directly to multicast UDP addresses. No RTP or other encapsulation is used by default — raw audio is sent on the configured multicast group and port.

Example destination: `udp://224.0.1.100:50001`

## Common Requirements for IP Audio Devices

Many commercial IP horns and speakers (including older Valcom VIP models) expect:

- **Codec**: G.711 μ-law (also called PCMU)
- **Sample Rate**: 8 kHz
- **Channels**: Mono
- **Packetization**: Often 20ms or 30ms audio frames
- **No RTP wrapper** in some legacy configurations (raw UDP audio)

The "legacy" encoding profile in this application is designed to match these expectations.

## Discovering Multicast Addresses

Most organizations using Valcom VIP devices configure multicast groups using the **Valcom VIP-102B Tool** (or equivalent configuration software).

Typical values you will see:
- Multicast addresses in the `224.0.1.0/24` range
- UDP port `50001` (very common)
- Separate groups for different buildings, floors, or horn types (e.g., indoor vs outdoor horns)

**Recommendation:** Document your multicast groups and which physical devices they reach. This becomes very important when debugging "some horns ring, others don't."

## "Play as Transmitted" Feature

The preview button applies a simple EQ curve intended to approximate what the audio will sound like after being decoded by a paging horn speaker.

Real horns typically:
- Roll off very low frequencies
- Have a presence boost in the 1.5–4 kHz range
- Have limited high-frequency response

The simulation is intentionally conservative and will not perfectly match every hardware model.

## Troubleshooting Audio Quality

Common causes of poor audio when using this system:

1. **Wrong encoding profile** — Sending 16 kHz or 24 kHz PCM to devices expecting 8 kHz G.711.
2. **Multicast not reaching the device** — Switch IGMP snooping, VLAN issues, or firewall rules.
3. **Source audio quality** — Very low-bitrate or heavily compressed source files sound worse after re-encoding.
4. **Volume / Gain** — Some devices have per-channel or per-group gain settings in their configuration tool.

## Testing Recommendations

- Start with short, clean bell tones rather than music or voice.
- Use the device's built-in test functions (if available) before sending audio from this system.
- Verify with a packet capture (Wireshark) on the target network if audio is not arriving.

## Further Reading

- Valcom VIP-102B Tool documentation
- RFC 3550 (RTP) — useful context even if not strictly used here
- Your network switch vendor's multicast / IGMP configuration guides

This document is intentionally high-level. Every network and device fleet has unique characteristics.