"""Original Maha Mrityunjaya TikTok sample inspired by Shiva devotional atmosphere.

This does NOT copy the copyrighted five-hour Mystica Music/Anandmurti Gurumaa
recording, voice, arrangement, branding, or artwork.
"""
from pathlib import Path
from . import cinematic_pilot as base

def main():
    from .production_style import reject_legacy
    reject_legacy("legacy Maha photograph preview")
    base.OUT = base.ROOT / "samples" / "Maha_Mrityunjaya_TikTok_Sample.mp4"
    base.CURRENT_MANTRA = {
        "title": "महामृत्युञ्जय मन्त्र",
        "reference": "ऋग्वेद ७.५९.१२",
        "sanskrit": (
            "ॐ त्र्यम्बकं यजामहे सुगन्धिं पुष्टिवर्धनम् । "
            "उर्वारुकमिव बन्धनान्मृत्योर्मुक्षीय मामृतात् ॥"
        ),
    }
    base.MANTRA = base.CURRENT_MANTRA["sanskrit"]
    base.EXPLANATION = [
        "आजको मन्त्र ऋग्वेदको सातौँ मण्डलबाट लिइएको महामृत्युञ्जय मन्त्र हो।",
        "यो मन्त्रमा हामी तीन नेत्र भएका रुद्रको आराधना गर्छौँ, जसले जीवनलाई पोषण दिनुहुन्छ।",
        "जसरी पाकेको फल लहराको बन्धनबाट सहजै छुट्छ, त्यसरी नै हामी मृत्युको भय र बन्धनबाट मुक्त होऔँ, अमृतत्वबाट होइन।",
        "यसले हामीलाई साहस, शान्ति र जीवनप्रति कृतज्ञ रहने प्रेरणा दिन्छ। ॐ शान्तिः।",
    ]
    base.PHOTOS = [
        ("https://images.unsplash.com/photo-1623942201704-4d67457d703c?fm=jpg&w=1300&q=82",
         "Ankit Dandhare", "https://unsplash.com/photos/statue-of-lord-shiva-holding-trident-8WIAaMixix4"),
        ("https://images.unsplash.com/photo-1753785494181-23f0bd79abd9?fm=jpg&w=1300&q=82",
         "Raghavendra Prasad", "https://unsplash.com/photos/a-giant-statue-of-lord-shiva-stands-tall-QUOdFNoE-ng"),
        ("https://images.unsplash.com/photo-1740910924105-13247b79c0a9?fm=jpg&w=1300&q=82",
         "Daniele Franchi", "https://unsplash.com/photos/a-statue-of-a-hindu-god-sitting-on-a-rock-7WMOmT7nNIU"),
    ]
    base.CHANT_ASSET = base.ROOT / "assets" / "chanting" / "mahamrityunjaya_human.ogg"
    base.REQUIRE_HUMAN_CHANT = True
    base.main()

if __name__ == "__main__":
    main()
