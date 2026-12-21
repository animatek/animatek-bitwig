// Compares the Nitro port of ATEK303 SEQ with the generator of the VCV module, pattern by
// pattern, and checks the notes it plays against the pattern grid.
//
//   test/run.sh            (translates the Nitro, builds this file and runs it)
//
// Needs AcidPattern.hpp from Animatek's VCV plugin (UZZ-VCV-RACK/src) on the include path.
#include "AcidPattern.hpp"
#include "seq.h"

#include <cstdio>
#include <cstdlib>
#include <memory>

static int failures = 0;

static void fail(const char* what, uint32_t seed, int scale, float d, float r, float a, float s, int index) {
	if (failures < 20)
		std::printf("MISMATCH %s seed=%u scale=%d dens=%.3f spread=%.3f acc=%.3f slide=%.3f at %d\n",
		            what, seed, scale, d, r, a, s, index);
	failures++;
}

static bool compare(atek303_seq& nitro, uint32_t seed, int scale, float dens, float spread, float acc, float slide) {
	AcidGenParams p;
	p.steps = ACID_MAX_STEPS;
	p.scale = scale;
	p.density = dens;
	p.accent = acc;
	p.slide = slide;
	p.range = spread;
	p.tie = 0.4f;
	AcidDualGenerator generator;
	AcidPatternV4 pattern;
	generator.generate(pattern, p, seed);
	AcidGen grid;
	pattern.render(grid);

	nitro.generate((int32_t) seed, scale, dens, spread, acc, slide);
	nitro.render();

	const int before = failures;
	if (nitro.pitch_length != pattern.pitchLength) fail("pitchLength", seed, scale, dens, spread, acc, slide, -1);
	for (int i = 0; i < ACID_MAX_STEPS; i++) {
		if (nitro.time_state[i] != (int) pattern.time[i]) fail("time", seed, scale, dens, spread, acc, slide, i);
		if (i < pattern.pitchLength) {
			const AcidPitchEvent& e = pattern.pitch[i];
			if (nitro.p_degree[i] != e.degree || nitro.p_octave[i] != e.octave
			    || nitro.p_accent[i] != (int) e.accent || nitro.p_slide[i] != (int) e.slideOut)
				fail("pitch", seed, scale, dens, spread, acc, slide, i);
		}
		if (nitro.g_gate[i] != (int) grid.gate[i] || nitro.g_tie[i] != (int) grid.tie[i]
		    || nitro.g_accent[i] != (int) grid.accent[i] || nitro.g_slide[i] != (int) grid.slide[i]
		    || nitro.g_degree[i] != grid.deg[i] || nitro.g_octave[i] != grid.oct[i])
			fail("grid", seed, scale, dens, spread, acc, slide, i);
	}
	if (nitro.last_contour != generator.lastContour) fail("contour", seed, scale, dens, spread, acc, slide, -1);
	return failures == before;
}

// Plays the pattern through process() at 120 BPM and checks every note against the grid.
static void check_playback(atek303_seq& nitro, uint32_t seed, int length, int scale) {
	nitro.seed = (int32_t) seed;
	nitro.steps = length;
	nitro.rate = 2;           // 1/16
	nitro.scale = scale;
	nitro.gate_len = 0.85f;
	nitro.transport_playing = true;
	const double rate = 48000.0, beats_per_frame = 2.0 / rate;
	nitro.beats_per_frame = (float) beats_per_frame;
	const int steps_played = length * 3;
	const long frames = (long) (steps_played * 0.25 / beats_per_frame) + 10;

	struct Event { long frame; int on; int key; float v; };
	std::vector<Event> events;
	for (long f = 0; f < frames; f++) {
		nitro.beat_time = f * beats_per_frame;
		nitro.process();
		for (auto& e : nitro.note_out) events.push_back({f, e.type == 1, e.key, e.v});
		nitro.note_out.clear();
	}

	// Rebuild what sounded at each step boundary: who is held, and which note started there.
	const long frames_per_step = (long) (0.25 / beats_per_frame + 0.5);
	int held = -1;
	size_t next_event = 0;
	for (int k = 0; k < steps_played; k++) {
		const int s = k % length;
		const int n = (s + 1) % length;
		const long boundary = k * frames_per_step;
		int started = -1, started_count = 0;
		float velocity = 0.f;
		bool overlap = false;
		while (next_event < events.size() && events[next_event].frame <= boundary) {
			const Event& e = events[next_event++];
			if (e.frame == boundary && e.on) {
				if (held >= 0) overlap = true;
				started = e.key;
				velocity = e.v;
				started_count++;
				held = e.key;
			}
			else if (!e.on) {
				if (e.key == held) held = -1;
			}
		}
		const bool gate = nitro.g_gate[s], tie = nitro.g_tie[s];
		const bool attack = gate && !tie;
		const int prev = (s + length - 1) % length;
		const bool slid_in = k > 0 && attack && nitro.g_gate[prev] && !nitro.g_tie[prev] && nitro.g_slide[prev]
		                     && !nitro.g_tie[s];
		const int key = 24 + 12 + nitro.semi_of(nitro.g_degree[s], nitro.g_octave[s], scale);
		bool same_key_slide = false;
		if (slid_in) {
			const int pkey = 24 + 12 + nitro.semi_of(nitro.g_degree[prev], nitro.g_octave[prev], scale);
			same_key_slide = pkey == key;
		}
		if (attack && !same_key_slide) {
			if (started != key || started_count != 1) {
				std::printf("PLAY seed=%u len=%d step %d: expected note %d, got %d (%d starts)\n", seed, length, k, key, started, started_count);
				failures++;
				return;
			}
			const float want = nitro.g_accent[s] ? 1.0f : 80.f / 127.f;
			if (std::fabs(velocity - want) > 1e-4f) {
				std::printf("PLAY seed=%u step %d: velocity %.3f, wanted %.3f\n", seed, k, velocity, want);
				failures++;
				return;
			}
			if (slid_in != overlap) {
				std::printf("PLAY seed=%u len=%d step %d: slide %d but overlap %d\n", seed, length, k, slid_in, overlap);
				failures++;
				return;
			}
		}
		else if (started >= 0) {
			std::printf("PLAY seed=%u len=%d step %d: a note started on a %s step\n", seed, length, k, tie ? "tie" : gate ? "slid" : "rest");
			failures++;
			return;
		}
		(void) n;
	}
	// Everything that starts must end: stop the transport and count.
	nitro.transport_playing = false;
	nitro.process();
	int balance = 0;
	for (auto& e : events) balance += e.on ? 1 : -1;
	for (auto& e : nitro.note_out) balance += e.type == 1 ? 1 : -1;
	nitro.note_out.clear();
	if (balance != 0) {
		std::printf("PLAY seed=%u: %d notes left hanging\n", seed, balance);
		failures++;
	}
}

int main() {
	auto nitro = std::make_unique<atek303_seq>();
	nitro->init();
	const float values[] = {0.0f, 0.05f, 0.3f, 0.45f, 0.5f, 0.65f, 0.8f, 1.0f};
	long patterns = 0;
	for (uint32_t seed = 1; seed <= 400; seed++) {
		for (int scale = 0; scale < ACID_SCALES_LEN; scale++) {
			const float d = values[1 + (seed + scale) % 7];
			const float r = values[(seed * 3 + scale) % 8];
			const float a = values[(seed * 5 + scale * 3) % 8];
			const float s = values[(seed * 7 + scale * 5) % 8];
			compare(*nitro, seed, scale, d, r, a, s);
			patterns++;
		}
	}
	// Large seeds and random controls.
	uint32_t x = 12345u;
	for (int i = 0; i < 20000; i++) {
		x ^= x << 13; x ^= x >> 17; x ^= x << 5;
		const uint32_t seed = 1u + (x & 0x7ffffffeu);
		const int scale = (int) (x % ACID_SCALES_LEN);
		auto u = [&]() { x ^= x << 13; x ^= x >> 17; x ^= x << 5; return (x >> 8) * (1.f / 16777216.f); };
		compare(*nitro, seed, scale, 0.05f + 0.95f * u(), u(), u(), u());
		patterns++;
	}
	std::printf("patterns compared: %ld, mismatches: %d\n", patterns, failures);

	const int pattern_failures = failures;
	int plays = 0;
	for (uint32_t seed = 1; seed <= 60; seed++) {
		auto player = std::make_unique<atek303_seq>();
		player->init();
		player->density = 0.5f + 0.5f * (seed % 3) / 2.f;
		player->accent_amount = 0.6f;
		player->slide_amount = 0.8f;
		player->spread = 0.45f;
		const int lengths[] = {16, 7, 64, 1};
		check_playback(*player, seed, lengths[seed % 4], (int) (seed % ACID_SCALES_LEN));
		plays++;
	}
	std::printf("playback runs: %d, failures: %d\n", plays, failures - pattern_failures);
	return failures ? 1 : 0;
}
