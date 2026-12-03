"""Short Sagar listening sample only. Does not publish anything."""
from pathlib import Path
from .voice import speak_nepali

SAMPLE = (
    "नमस्कार। आज हामी ऋग्वेदको प्रसिद्ध गायत्री मन्त्र र यसको नेपाली भावार्थ बुझ्नेछौँ। "
    "यो मन्त्रले हाम्रो बुद्धिलाई ज्ञान, विवेक र उज्यालो बाटोतर्फ प्रेरित गर्न प्रार्थना गर्दछ। "
    "प्रत्येक नयाँ दिन राम्रो सोच र असल कर्मबाट सुरु गरौँ।"
)

if __name__ == "__main__":
    output = Path("output/sagar_nepali_sample.mp3")
    speak_nepali(SAMPLE, output, preview_only=True)
    print(f"Created narration sample: {output} ({output.stat().st_size} bytes)")
