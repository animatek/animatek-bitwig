// Reference renderer: runs the real Rings DSP (rings::Part, Emilie Gillet, MIT) as the firmware
// does with the internal exciter, V/OCT and STRUM patched, and writes float32 stereo (OUT, AUX).
//
//   rings_ref <out.f32> <model> <polyphony> <structure> <brightness> <damping> <position>
//             <seconds> <tonic> <t:note> [<t:note> ...]
//
// A note event sets the V/OCT note (semitones above the tonic) and strums at time t (seconds).
// Build: test/build_ref.sh

#include <cstdio>
#include <cstdlib>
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

  strummer.Init(0.01f, kSampleRate / kMaxBlockSize);
  part.Init(reverb_buffer);
  part.set_polyphony(polyphony);
  part.set_model(static_cast<ResonatorModel>(model));

  long blocks = static_cast<long>(seconds * kSampleRate / kMaxBlockSize);
  float in[kMaxBlockSize] = { 0.0f };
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
    ps.internal_exciter = true;
    ps.internal_strum = false;
    ps.internal_note = false;
    ps.strum = strum;
    ps.tonic = tonic;
    ps.note = note;
    ps.fm = 0.0f;
    // CvScaler: chord from STRUCTURE, with hysteresis.
    float c = patch.structure * static_cast<float>(kNumChords - 1);
    float hysteresis = c - chord > 0.0f ? -0.1f : +0.1f;
    chord = static_cast<int32_t>(c + hysteresis + 0.5f);
    CONSTRAIN(chord, 0, kNumChords - 1);
    ps.chord = chord;
    strummer.Process(NULL, kMaxBlockSize, &ps);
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
