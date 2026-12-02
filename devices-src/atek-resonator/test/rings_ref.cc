// Reference renderer: runs the real Rings DSP (rings::Part, Emilie Gillet, MIT) as the firmware
// does with the internal exciter, V/OCT and STRUM patched, and writes float32 stereo (OUT, AUX).
//
//   rings_ref <out.f32> <model> <polyphony> <structure> <brightness> <damping> <position>
//             <seconds> <tonic> <t:note> [<t:note> ...]
//
// A note event sets the V/OCT note (semitones above the tonic) and strums at time t (seconds).
//
// With RINGS_INPUT=<file.f32> (mono float32 at 48 kHz) that audio goes into IN, as with a cable in IN:
// the firmware's noise gate (rings.cc), no internal exciter. RINGS_MODE picks what else is patched:
//   notes  V/OCT and STRUM patched: the note events set the pitch and strum (default)
//   onset  V/OCT and STRUM unpatched: note 0, tonic 12 + RINGS_TRANSPOSE (0-60, not quantized),
//          and the Strummer strums on the onsets it detects in the input
// Build: test/build_ref.sh

#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>

#include "rings/dsp/part.h"
#include "rings/dsp/strummer.h"

using namespace rings;

static uint16_t reverb_buffer[32768];
static Part part;
static Strummer strummer;

int main(int argc, char** argv) {
  if (argc < 11) {
    std::fprintf(stderr, "usage: see source\n");
    return 1;
  }
  const char* path = argv[1];
  int model = std::atoi(argv[2]);
  int polyphony = std::atoi(argv[3]);
  Patch patch;
  patch.structure = std::atof(argv[4]);
  patch.brightness = std::atof(argv[5]);
  patch.damping = std::atof(argv[6]);
  patch.position = std::atof(argv[7]);
  float seconds = std::atof(argv[8]);
  float tonic = std::atof(argv[9]);
  std::vector<std::pair<long, float> > events;
  for (int i = 10; i < argc; ++i) {
    float t, n;
    std::sscanf(argv[i], "%f:%f", &t, &n);
    events.push_back(std::make_pair(static_cast<long>(t * kSampleRate / kMaxBlockSize), n));
  }

  std::vector<float> input;
  const char* input_path = std::getenv("RINGS_INPUT");
  if (input_path) {
    FILE* fi = std::fopen(input_path, "rb");
    float x;
    while (std::fread(&x, sizeof(float), 1, fi) == 1) input.push_back(x);
    std::fclose(fi);
  }
  bool external = input_path != NULL;
  bool onset_mode = external && std::getenv("RINGS_MODE") && !std::strcmp(std::getenv("RINGS_MODE"), "onset");
  float transpose = std::getenv("RINGS_TRANSPOSE") ? std::atof(std::getenv("RINGS_TRANSPOSE")) : 0.0f;
  float in_level = 0.0f;
  const float kNoiseGateThreshold = 0.00003f;

  strummer.Init(0.01f, kSampleRate / kMaxBlockSize);
  part.Init(reverb_buffer);
  part.set_polyphony(polyphony);
  part.set_model(static_cast<ResonatorModel>(model));

  long blocks = static_cast<long>(seconds * kSampleRate / kMaxBlockSize);
  float in[kMaxBlockSize] = { 0.0f };
  size_t input_pos = 0;
  float out[kMaxBlockSize];
  float aux[kMaxBlockSize];
  std::vector<float> data;
  float note = 0.0f;
  int32_t chord = 0;
  size_t next_event = 0;
  for (long b = 0; b < blocks; ++b) {
    bool strum = false;
    while (next_event < events.size() && events[next_event].first == b) {
      note = events[next_event].second;
      strum = true;
      ++next_event;
    }
    PerformanceState ps;
    ps.internal_exciter = !external;
    ps.internal_strum = onset_mode;
    ps.internal_note = onset_mode;
    ps.strum = strum;
    ps.tonic = tonic;
    ps.note = note;
    if (onset_mode) {
      ps.strum = false;
      ps.note = 0.0f;
      ps.tonic = 12.0f + transpose;
    }
    if (external) {
      // rings.cc: the noise gate on the input.
      for (size_t i = 0; i < kMaxBlockSize; ++i) {
        float in_sample = input_pos < input.size() ? input[input_pos] : 0.0f;
        ++input_pos;
        float error = in_sample * in_sample - in_level;
        in_level += error * (error > 0.0f ? 0.1f : 0.0001f);
        float gain = in_level <= kNoiseGateThreshold ? (1.0f / kNoiseGateThreshold) * in_level : 1.0f;
        in[i] = gain * in_sample;
      }
    }
    ps.fm = 0.0f;
    // CvScaler: chord from STRUCTURE, with hysteresis.
    float c = patch.structure * static_cast<float>(kNumChords - 1);
    float hysteresis = c - chord > 0.0f ? -0.1f : +0.1f;
    chord = static_cast<int32_t>(c + hysteresis + 0.5f);
    CONSTRAIN(chord, 0, kNumChords - 1);
    ps.chord = chord;
    strummer.Process(external ? in : NULL, kMaxBlockSize, &ps);
    part.Process(ps, patch, in, out, aux, kMaxBlockSize);
    for (size_t i = 0; i < kMaxBlockSize; ++i) {
      data.push_back(out[i]);
      data.push_back(aux[i]);
    }
  }
  FILE* f = std::fopen(path, "wb");
  std::fwrite(&data[0], sizeof(float), data.size(), f);
  std::fclose(f);
  return 0;
}
