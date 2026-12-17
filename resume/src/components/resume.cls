\NeedsTeXFormat{LaTeX2e}
\ProvidesClass{resume}[2026/10/21 One-page resume class]
\LoadClass[10pt,a4paper]{article}

\RequirePackage[top=0.3in,bottom=0.3in,left=0.45in,right=0.45in]{geometry}
\RequirePackage{xcolor}
\RequirePackage{enumitem}
\RequirePackage{titlesec}
\RequirePackage[hidelinks]{hyperref}

\pagestyle{empty}
\setlength{\parindent}{0pt}
\setlength{\tabcolsep}{0pt}
\raggedbottom
\raggedright

% Section headings: small caps with a rule
\titleformat{\section}{\scshape\raggedright\large}{}{0em}{}[\vspace{-3pt}\titlerule]
\titlespacing*{\section}{0pt}{5pt}{3pt}
