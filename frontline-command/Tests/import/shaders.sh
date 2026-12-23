#!/bin/bash
# Compiles the hand-written shader code (Unreal/Import/Shaders) the way Unreal wraps it, with a stand-in for what the engine provides.
set -e; cd "$(dirname "$0")"; T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT
one() { # name, result type, textures, plain inputs, the call
	{ echo '#define GetMaterialSharedSampler(a,b) b
struct FView { SamplerState MaterialTextureBilinearWrapedSampler; };
SamplerState VS; static struct { float X; } Dummy; struct VV { float Y; };
#define View_ VS
float4 Texture2DSample(Texture2D T, SamplerState S, float2 U) { return T.Sample(S, U); }
float4 Texture2DSampleBias(Texture2D T, SamplerState S, float2 U, float B) { return T.SampleBias(S, U, B); }
float4 UnpackNormalMap(float4 C) { float2 N = C.xy * 2 - 1; return float4(N, sqrt(saturate(1 - dot(N, N))), 1); }'
	A=""; C=""; for t in $3; do echo "Texture2D G$t; SamplerState S$t;"; A+="Texture2D $t, SamplerState ${t}Sampler, "; C+="G$t, S$t, "; done
	echo "$2 Custom(${A}$4) {"; sed 's/View\.MaterialTextureBilinearWrapedSampler/VS/g' "../../Unreal/Import/Shaders/$1.usf"; echo "}"
	echo "float4 main(float3 A : TEXCOORD0, float3 B : TEXCOORD1, float4 D : TEXCOORD2) : SV_Target { return float4(Custom(${C}$5)$6); }"; } > "$T/$1.frag"
	glslangValidator -D -S frag -e main -V -o "$T/x.spv" "$T/$1.frag" > "$T/log" || { cat "$T/log"; exit 1; }; echo "$1 OK"
}
one Land float4 "MaskA MaskB Tint Grain Turf Meadow Leaves Plough Soil Rock Gravel" "float3 At, float2 Uv, float Away" "A, D.xy, D.z" ""
one LandNormal float3 "MaskA MaskB TurfN LeavesN PloughN SoilN RockN GravelN" "float3 At, float2 Uv, float Away, float3 Up" "A, D.xy, D.z, B" ", 1"
one Smoke float2 "Grain" "float2 Uv, float Solid" "A.xy, D.x" ".xyxy"
one Water float3 "" "float3 At, float Away, float T" "A, D.x, D.y" ", 1"
