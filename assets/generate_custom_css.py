#!/usr/bin/env python3
import os
from pathlib import Path
from dash_app.components.layout.global_vars import (
    ORIGINAL_DARK, LIGHT_THEME, SOLARIZED_DARK, SOLARIZED_LIGHT, MONOKAI,
    DRACULA, NORD, GRUVBOX_DARK, GRUVBOX_LIGHT, ONE_DARK
)

def get_theme_colors(theme):
    """Return scrollbar and background colors based on the selected theme."""
    if theme == ORIGINAL_DARK:
        return {
            'background': '#1a1a1a',
            'scrollbar_track': '#2e2e2e',
            'scrollbar_thumb': '#5c5c5c',
            'scrollbar_thumb_hover': '#787878'
        }
    elif theme == LIGHT_THEME:
        return {
            'background': '#ffffff',
            'scrollbar_track': '#e0e0e0',
            'scrollbar_thumb': '#a0a0a0',
            'scrollbar_thumb_hover': '#808080'
        }
    elif theme == SOLARIZED_DARK:
        return {
            'background': '#002b36',
            'scrollbar_track': '#073642',
            'scrollbar_thumb': '#586e75',
            'scrollbar_thumb_hover': '#839496'
        }
    elif theme == SOLARIZED_LIGHT:
        return {
            'background': '#fdf6e3',
            'scrollbar_track': '#eee8d5',
            'scrollbar_thumb': '#93a1a1',
            'scrollbar_thumb_hover': '#657b83'
        }
    elif theme == MONOKAI:
        return {
            'background': '#272822',
            'scrollbar_track': '#3e3d32',
            'scrollbar_thumb': '#75715e',
            'scrollbar_thumb_hover': '#a59f85'
        }
    elif theme == DRACULA:
        return {
            'background': '#282a36',
            'scrollbar_track': '#44475a',
            'scrollbar_thumb': '#6272a4',
            'scrollbar_thumb_hover': '#bd93f9'
        }
    elif theme == NORD:
        return {
            'background': '#2e3440',
            'scrollbar_track': '#3b4252',
            'scrollbar_thumb': '#4c566a',
            'scrollbar_thumb_hover': '#81a1c1'
        }
    elif theme == GRUVBOX_DARK:
        return {
            'background': '#282828',
            'scrollbar_track': '#3c3836',
            'scrollbar_thumb': '#665c54',
            'scrollbar_thumb_hover': '#bdae93'
        }
    elif theme == GRUVBOX_LIGHT:
        return {
            'background': '#fbf1c7',
            'scrollbar_track': '#ebdbb2',
            'scrollbar_thumb': '#bdae93',
            'scrollbar_thumb_hover': '#8f3f71'
        }
    elif theme == ONE_DARK:
        return {
            'background': '#282c34',
            'scrollbar_track': '#353b45',
            'scrollbar_thumb': '#5c6370',
            'scrollbar_thumb_hover': '#abb2bf'
        }
    else:
        # Default to ORIGINAL_DARK
        return {
            'background': '#1a1a1a',
            'scrollbar_track': '#2e2e2e',
            'scrollbar_thumb': '#5c5c5c',
            'scrollbar_thumb_hover': '#787878'
        }

def generate_css(theme, output_path='assets/custom_scrollbar.css'):
    """Generate a CSS file with scrollbar and background styles for the given theme."""
    colors = get_theme_colors(theme)
    
    css_content = f"""
    /* Custom Scrollbar and Background Styles */
    body {{
        background-color: {colors['background']} !important;
        margin: 0;
        padding: 0;
    }}

    /* Webkit-based browsers (Chrome, Safari, Edge) */
    ::-webkit-scrollbar {{
        width: 12px;
        height: 12px;
    }}

    ::-webkit-scrollbar-track {{
        background: {colors['scrollbar_track']};
    }}

    ::-webkit-scrollbar-thumb {{
        background: {colors['scrollbar_thumb']};
        border-radius: 6px;
    }}

    ::-webkit-scrollbar-thumb:hover {{
        background: {colors['scrollbar_thumb_hover']};
    }}

    /* Firefox */
    * {{
        scrollbar-color: {colors['scrollbar_thumb']} {colors['scrollbar_track']};
    }}
    """

    # Ensure the output directory exists
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    # Write the CSS file
    with open(output_path, 'w') as f:
        f.write(css_content.strip())
    
    print(f"Generated CSS file at {output_path}")

if __name__ == '__main__':
    # Example: Generate CSS for the selected style (e.g., ORIGINAL_DARK)
    # Replace with the selected_style from your app
    selected_style = ORIGINAL_DARK  # This should come from your app's selected_style
    generate_css(selected_style)