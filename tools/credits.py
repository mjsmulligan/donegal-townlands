"""Credit text for images that carry a licence condition (docs/MEDIA_SPEC.md, scope `census`).

A media.csv row names one of these keys in its `credit` column. The story page lists, under "Credits and
licences", the credit of every key its images use, and a one line short credit sits under each image.
The wording is the custodian's own. Where the custodian gives exact words, they are kept as given and
never reworded. Standard library only.

Keys:
    nai1926   National Archives of Ireland, 1926 Census images (CC BY 4.0). Wording given by the user
              from the NAI reuse page, 2026-11-26.
    nli       National Library of Ireland, Catholic Parish Registers images (NLI Licence, non-commercial).
              The terms give no fixed wording, so this is ours, built from what they require (credit the
              NLI, a licence notice, a link to the terms, a statement of changes, no implied endorsement).
              Terms: https://registers.nli.ie/terms_of_use_en.pdf, read 2026-11-27.
    gro       General Register Office, civil registration images from irishgenealogy.ie. The wording is the
              form the user gave on 2026-12-21: "Civil <Birth|Marriage|Death> Register entry for [Name], [Date],
              [Registration District], Group Registration ID [Number]. Image courtesy of the General Register
              Office". The credit line is the last sentence; the entry details are in each row's reference.
"""

CREDITS = {
    'nai1926': {
        'short': 'National Archives of Ireland, 1926 Census, CC BY 4.0',
        'text': ('This work includes content from records of the 1926 Census of Ireland, made available by the '
                 'National Archives of Ireland under the Creative Commons Attribution 4.0 International (CC BY 4.0) '
                 'licence. Please see further'),
        'link_word': 'here',
        'link': 'https://nationalarchives.ie/search-the-1926-census-2/permission-to-reuse-census-1926/',
        # CC BY 4.0 asks that changes are indicated. The images are converted and resized, never cropped.
        'modified': 'Images converted and resized for display.',
    },
    'nli': {
        'short': 'National Library of Ireland, Catholic Parish Registers, NLI Licence',
        'text': ('This work includes images from the Catholic Parish Registers at the National Library of Ireland '
                 '(registers.nli.ie), used under the NLI Licence for non-commercial purposes. This site is not '
                 'connected with, or endorsed by, the National Library of Ireland. Please see the terms of use'),
        'link_word': 'here',
        'link': 'https://registers.nli.ie/terms_of_use_en.pdf',
        'modified': ('Images converted to greyscale JPEG and resized for display. Register entries are cropped from the page '
                     'and their contrast adjusted.'),
        # the line under one image; the full notice is in the page's credits
        'image_line': 'National Library of Ireland, NLI Licence.',
    },
    'gro': {
        'short': 'Image courtesy of the General Register Office',
        'text': 'Image courtesy of the General Register Office',
        'link_word': 'irishgenealogy.ie',
        'link': 'https://civilrecords.irishgenealogy.ie/',
        'modified': 'Pages converted from the black and white scan to greyscale JPEG and resized for display.',
    },
}


def credit_block(key):
    """The page data for one credit key: {short, text, link_word, link, modified}. KeyError if unknown."""
    return dict(CREDITS[key])
