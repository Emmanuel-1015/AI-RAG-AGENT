"""Colors taken from qnb.com: maroon #84033A and blue #005BA5."""

CSS = """
<style>
  .stApp {
    background: #F4F6F8;
    color: #102033;
    font-family: "Segoe UI", "Helvetica Neue", Arial, sans-serif;
  }
  .block-container {
    max-width: 1120px;
    padding-top: 1.25rem;
    padding-bottom: 3rem;
  }
  header[data-testid="stHeader"] {
    background: transparent;
  }
  section[data-testid="stSidebar"] {
    background: #FFFFFF;
    border-right: 1px solid #E4E9EE;
    border-top: 4px solid #84033A;
  }
  section[data-testid="stSidebar"] .side-title {
    color: #84033A;
    font-size: 0.78rem;
    font-weight: 600;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    margin: 0 0 0.35rem 0;
  }
  .rd-hero {
    background: #84033A;
    border-radius: 18px;
    padding: 28px 32px 22px;
    position: relative;
    overflow: hidden;
    margin-bottom: 0.4rem;
  }
  .rd-hero:after {
    content: "";
    position: absolute;
    left: 0;
    right: 0;
    bottom: 0;
    height: 4px;
    background: #005BA5;
  }
  .rd-kicker {
    color: #F6D5DE;
    font-size: 0.75rem;
    font-weight: 600;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    margin: 0;
  }
  .rd-hero h1 {
    color: #FFFFFF;
    font-size: 2.15rem;
    line-height: 1.15;
    font-weight: 600;
    margin: 0.3rem 0 0.45rem;
  }
  .rd-lede {
    color: #F8E8ED;
    font-size: 1.02rem;
    line-height: 1.5;
    max-width: 40rem;
    margin: 0;
  }
  .rd-stats {
    display: flex;
    flex-wrap: wrap;
    gap: 1.5rem;
    margin-top: 1.15rem;
  }
  .rd-stats div {
    min-width: 5.5rem;
  }
  .rd-stats strong {
    display: block;
    color: #FFFFFF;
    font-size: 1.35rem;
    font-weight: 600;
  }
  .rd-stats span {
    color: #F3D0DA;
    font-size: 0.78rem;
    letter-spacing: 0.04em;
    text-transform: uppercase;
  }
  .pill {
    display: inline-block;
    border-radius: 999px;
    padding: 0.28rem 0.7rem;
    font-size: 0.82rem;
    font-weight: 600;
    margin: 0.15rem 0.35rem 0.15rem 0;
  }
  .pill.ready {
    background: #E7F2FA;
    color: #005BA5;
  }
  .pill.wait {
    background: #F8E8EE;
    color: #84033A;
  }
  .empty {
    background: #FFFFFF;
    border: 1px solid #E4E9EE;
    border-radius: 16px;
    padding: 1.4rem 1.5rem;
    margin: 0.5rem 0 1rem;
  }
  .empty h3 {
    color: #84033A;
    margin: 0 0 0.35rem;
    font-size: 1.15rem;
  }
  .empty p, .quiet {
    color: #5C6B7A;
    margin: 0;
    line-height: 1.5;
  }
  .user-card, .answer-card, .doc-card, .cite, .claim, .score-card {
    border-radius: 14px;
    padding: 0.95rem 1.1rem;
    margin: 0.55rem 0;
  }
  .user-card {
    background: #F8E8EE;
    border-left: 4px solid #005BA5;
    margin-left: 12%;
    color: #3A1020;
    line-height: 1.5;
  }
  .answer-card, .doc-card, .cite, .claim, .score-card {
    background: #FFFFFF;
    border: 1px solid #E4E9EE;
  }
  .answer-card {
    border-left: 4px solid #84033A;
  }
  .answer-card h1, .answer-card h2, .answer-card h3 {
    color: #84033A;
    font-size: 1.05rem;
    margin: 0.8rem 0 0.3rem;
  }
  .answer-card p, .claim p, .cite p {
    line-height: 1.55;
    margin: 0.35rem 0;
  }
  .doc-card h3, .file {
    margin: 0;
    font-size: 1.02rem;
    color: #102033;
    overflow-wrap: anywhere;
  }
  .doc-card .meta, .cite header, .claim .who {
    color: #5C6B7A;
    font-size: 0.84rem;
  }
  .inline-cite {
    display: inline-block;
    background: #E7F2FA;
    color: #005BA5;
    font-weight: 600;
    border-radius: 999px;
    padding: 0.05rem 0.45rem;
    white-space: nowrap;
  }
  .passages-title {
    color: #84033A;
    font-weight: 600;
    margin: 0.9rem 0 0.25rem;
  }
  .cite {
    border-left: 4px solid #005BA5;
  }
  .cite.used {
    border-left-color: #84033A;
  }
  .cite header, .claim header {
    display: flex;
    flex-wrap: wrap;
    gap: 0.4rem;
    align-items: center;
    margin-bottom: 0.35rem;
  }
  .cite p {
    white-space: pre-wrap;
    color: #102033;
  }
  .page, .tag {
    border-radius: 999px;
    padding: 0.12rem 0.5rem;
    font-size: 0.75rem;
    font-weight: 600;
  }
  .page {
    background: #E7F2FA;
    color: #005BA5;
  }
  .tag {
    background: #F4F6F8;
    color: #5C6B7A;
  }
  .tag.cited {
    background: #F8E8EE;
    color: #84033A;
  }
  .file {
    color: #102033;
    font-weight: 600;
  }
  .claim {
    min-height: 8rem;
  }
  .claim h4 {
    margin: 0 0 0.35rem;
    color: #84033A;
    font-size: 0.78rem;
    letter-spacing: 0.06em;
    text-transform: uppercase;
  }
  .score-card {
    border-top: 4px solid #005BA5;
  }
  .score-card strong {
    color: #84033A;
    font-size: 1.4rem;
  }
  .rd-footer {
    color: #5C6B7A;
    font-size: 0.82rem;
    margin-top: 1.5rem;
  }
  div[data-testid="stFileUploader"] section {
    background: #FFFFFF;
    border: 1.5px dashed #C9A3B0;
    border-radius: 14px;
  }
  button[data-testid="stBaseButton-primary"] {
    background: #84033A;
    border: 1px solid #84033A;
    color: #FFFFFF;
  }
  button[data-testid="stBaseButton-primary"]:hover {
    background: #6A022E;
    border-color: #6A022E;
    color: #FFFFFF;
  }
  button[data-testid="stBaseButton-secondary"] {
    background: #FFFFFF;
    color: #84033A;
    border: 1px solid #E4C5D0;
  }
  button[data-testid="stBaseButton-secondary"]:hover {
    border-color: #84033A;
    color: #6A022E;
  }
  button[data-baseweb="tab"] {
    font-weight: 600;
  }
  button[data-baseweb="tab"][aria-selected="true"] {
    color: #84033A !important;
  }
  div[data-baseweb="tab-highlight"] {
    background-color: #84033A !important;
  }
  footer {visibility: hidden;}
</style>
"""
