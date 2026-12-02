// Runs atek_resonator.nitro translated to C++ (tools/nitro2cpp.py) with the same arguments as
// rings_ref, so the device's own code can be compared with the Python port outside Bitwig.
//   nitro_run <out.f32> <model> <polyphony> <structure> <brightness> <damping> <position>
//             <seconds> <tonic, ignored: the device's is 48> <t:note> ...
// A note is (tonic 48) + note; a note at t starts the block that contains t, as in Bitwig.
// RINGS_INPUT / RINGS_MODE / RINGS_TRANSPOSE as for rings_ref run it as Atek Resonator FX (fx_device):
// the input on both channels, Strum = Input (onset) or Notes, Frequency = RINGS_TRANSPOSE. The FX
// resonates the previous input block, so its output is rings_ref's 24 samples late, and the notes
// are given 24 samples late too so that they meet the same input.
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>

#include "atek_resonator.h"

static atek_resonator dev;

int main(int argc, char** argv) {
  if (argc < 10) return 1;
  dev.model = std::atoi(argv[2]);
  dev.polyphony = std::atoi(argv[3]) - 1;
  dev.structure = std::atof(argv[4]);
  dev.brightness = std::atof(argv[5]);
  dev.damping = std::atof(argv[6]);
  dev.position = std::atof(argv[7]);
  dev.volume = 0.5f;
  dev.width = getenv("WIDTH") ? std::atof(getenv("WIDTH")) : 1.0f;
  dev.ratio_num = getenv("RATIO_NUM") ? std::atoi(getenv("RATIO_NUM")) : 1;
  dev.ratio_den = getenv("RATIO_DEN") ? std::atoi(getenv("RATIO_DEN")) : 1;
  dev.detune_hz = getenv("HZ") ? std::atof(getenv("HZ")) : 0.0f;
  dev.stereo_detune = getenv("STEREO") != NULL;
  double seconds = std::atof(argv[8]);
  std::vector<std::pair<long, int> > events;
  for (int i = 10; i < argc; ++i) {
    float t, n;
    std::sscanf(argv[i], "%f:%f", &t, &n);
    // the block as rings_ref computes it, in float32 (2.1 s is block 4199)
    events.push_back(std::make_pair(static_cast<long>(t * 48000.0f / 24.0f) * 24, 48 + static_cast<int>(n)));
  }
  std::vector<float> input;
  const char* input_path = getenv("RINGS_INPUT");
  if (input_path) {
    FILE* fi = std::fopen(input_path, "rb");
    float x;
    while (std::fread(&x, sizeof(float), 1, fi) == 1) input.push_back(x);
    std::fclose(fi);
    dev.fx_device = true;
    dev.strum_source = (getenv("RINGS_MODE") && !std::strcmp(getenv("RINGS_MODE"), "onset")) ? 0 : 1;
    dev.frequency = getenv("RINGS_TRANSPOSE") ? std::atof(getenv("RINGS_TRANSPOSE")) : 36.0f;
    dev.mix = 1.0f;
    for (size_t i = 0; i < events.size(); ++i) events[i].first += 24;
  }
  dev.init();
  long total = static_cast<long>(seconds * 48000.0 / 24.0) * 24;
  std::vector<float> data;
  size_t next = 0;
  for (long s = 0; s < total; ++s) {
    while (next < events.size() && events[next].first == s) {
      dev.note_event(true, events[next].second, 0.8);
      ++next;
    }
    float x = static_cast<size_t>(s) < input.size() ? input[s] : 0.0f;
    dev.in[0] = x;
    dev.in[1] = x;
    dev.process();
    // the output mixer (atek_resonator_mix.nitro) with empty ODD and EVEN chains
    data.push_back(dev.odd_out[0] + dev.even_out[0] + dev.dry_out[0]);
    data.push_back(dev.odd_out[1] + dev.even_out[1] + dev.dry_out[1]);
  }
  FILE* f = std::fopen(argv[1], "wb");
  std::fwrite(&data[0], sizeof(float), data.size(), f);
  std::fclose(f);
  return 0;
}
