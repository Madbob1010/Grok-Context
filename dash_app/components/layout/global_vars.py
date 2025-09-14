from dash import dcc, html
from .data_load_tab import get_data_load_content
from .data_view_tab import get_data_view_content
from .mt5_trading_tab import get_mt5_trading_content

def get_layout(selected_style):
    """Return the Dash app layout with the selected style."""
    COLORS = selected_style['COLORS']
    return html.Div([
        html.H1("Trading Strategy Backtesting Dashboard", style={'textAlign': 'center', 'color': COLORS['text']}),
        dcc.Tabs(id='tabs', value='data-view', children=[
            dcc.Tab(label='Data View', value='data-view', 
                    style={
                        'color': COLORS['text'], 
                        'backgroundColor': COLORS['accent'], 
                        'border': COLORS['border'],
                        'padding': '10px',
                        'margin': '0'
                    },
                    selected_style={
                        'color': COLORS['text'], 
                        'backgroundColor': COLORS['background'], 
                        'border': COLORS['border'],
                        'fontWeight': 'bold',
                        'padding': '10px',
                        'margin': '0'
                    }),
            dcc.Tab(label='Data Load', value='data-load', 
                    style={
                        'color': COLORS['text'], 
                        'backgroundColor': COLORS['accent'], 
                        'border': COLORS['border'],
                        'padding': '10px',
                        'margin': '0'
                    },
                    selected_style={
                        'color': COLORS['text'], 
                        'backgroundColor': COLORS['background'], 
                        'border': COLORS['border'],
                        'fontWeight': 'bold',
                        'padding': '10px',
                        'margin': '0'
                    }),
            dcc.Tab(label='MT5 Trading', value='mt5-trading', 
                    style={
                        'color': COLORS['text'], 
                        'backgroundColor': COLORS['accent'], 
                        'border': COLORS['border'],
                        'padding': '10px',
                        'margin': '0'
                    },
                    selected_style={
                        'color': COLORS['text'], 
                        'backgroundColor': COLORS['background'], 
                        'border': COLORS['border'],
                        'fontWeight': 'bold',
                        'padding': '10px',
                        'margin': '0'
                    }),
        ], style={
            'backgroundColor': COLORS['background'], 
            'border': COLORS['border'],
            'margin': '0',
            'padding': '0',
            'width': '100%'
        }),
        html.Div(id='tabs-content', style={
            'backgroundColor': COLORS['background'], 
            'padding': '20px', 
            'border': COLORS['border'],
            'overflowY': 'auto',  # Enable vertical scrolling
            'scrollbarWidth': 'thin',  # Thin scrollbar
            'scrollbarColor': f'{COLORS["accent"]} {COLORS["background"]}'  # Custom scrollbar thumb and track colors
        })
    ], style={
        'backgroundColor': COLORS['background'], 
        'minHeight': '100vh',
        'color': COLORS['text'],
        'border': COLORS['border'],
        'margin': '0',  # Remove default margins
        'padding': '0',  # Remove default padding
        'width': '100vw',  # Full viewport width
        'boxSizing': 'border-box'  # Ensure padding doesn't add to width
    })

def get_tabs_content(value, selected_style):
    """Return content based on selected tab with the selected style."""
    COLORS = selected_style['COLORS']
    if value == 'data-load':
        return get_data_load_content(selected_style)
    elif value == 'data-view':
        return get_data_view_content(selected_style)
    elif value == 'mt5-trading':
        return get_mt5_trading_content(selected_style)
    return html.P("Select a tab to view content.", style={'color': COLORS['text']})

# 1. Original Dark Theme
ORIGINAL_DARK = {
    'COLORS': {
        'background': '#1A1A1A',  # Dark gray background
        'text': '#FFFFFF',        # White text
        'accent': '#2C2C2C',      # Slightly lighter gray for inputs
        'border': '1px solid #FFFFFF'  # White border
    },
    'button_style': {
        'fontSize': '18px',
        'padding': '12px 24px',
        'backgroundColor': '#1abc9c',
        'color': 'white',
        'border': 'none',
        'borderRadius': '6px',
        'cursor': 'pointer',
        'boxShadow': '0 4px 8px rgba(0, 0, 0, 0.2)',
        'transition': 'background-color 0.3s ease'
    },
    'dropdown_style': {
        'width': '60%',
        'padding': '10px',
        'border': '1px solid #FFFFFF',
        'borderRadius': '6px',
        'backgroundColor': '#2C2C2C',
        'color': '#FFFFFF',
        'fontSize': '16px',
        'boxShadow': '0 2px 6px rgba(0,0,0,0.1)',
        'marginBottom': '12px'
    },
    'input_style': {
        'width': '60%',
        'padding': '10px',
        'border': '1px solid #FFFFFF',
        'borderRadius': '6px',
        'backgroundColor': '#2C2C2C',
        'color': '#FFFFFF',
        'fontSize': '16px',
        'boxShadow': '0 2px 6px rgba(0,0,0,0.05)',
        'marginBottom': '12px'
    },
    'date_picker_range_style': {
        'width': '60%',
        'padding': '10px',
        'border': '1px solid #FFFFFF',
        'borderRadius': '6px',
        'backgroundColor': '#2C2C2C',
        'color': '#FFFFFF',
        'fontSize': '16px',
        'boxShadow': '0 2px 6px rgba(0,0,0,0.1)',
        'marginBottom': '20px'
    }
}

# 2. Light Theme (Modified)
LIGHT_THEME = {
    'COLORS': {
        'background': '#E6E6E6',  # Light gray background
        'text': '#000000',        # Black text
        'accent': '#D3D3D3',      # Slightly darker gray for inputs
        'border': '1px solid #000000'  # Black border
    },
    'button_style': {
        'fontSize': '18px',
        'padding': '12px 24px',
        'backgroundColor': '#3498db',
        'color': 'white',
        'border': 'none',
        'borderRadius': '6px',
        'cursor': 'pointer',
        'boxShadow': '0 4px 8px rgba(0, 0, 0, 0.1)',
        'transition': 'background-color 0.3s ease'
    },
    'dropdown_style': {
        'width': '60%',
        'padding': '10px',
        'border': '1px solid #000000',
        'borderRadius': '6px',
        'backgroundColor': '#D3D3D3',
        'color': '#000000',
        'fontSize': '16px',
        'boxShadow': '0 2px 6px rgba(0,0,0,0.05)',
        'marginBottom': '12px'
    },
    'input_style': {
        'width': '60%',
        'padding': '10px',
        'border': '1px solid #000000',
        'borderRadius': '6px',
        'backgroundColor': '#D3D3D3',
        'color': '#000000',
        'fontSize': '16px',
        'boxShadow': '0 2px 6px rgba(0,0,0,0.05)',
        'marginBottom': '12px'
    },
    'date_picker_range_style': {
        'width': '60%',
        'padding': '10px',
        'border': '1px solid #000000',
        'borderRadius': '6px',
        'backgroundColor': '#D3D3D3',
        'color': '#000000',
        'fontSize': '16px',
        'boxShadow': '0 2px 6px rgba(0,0,0,0.05)',
        'marginBottom': '20px'
    }
}

# 3. Solarized Dark
SOLARIZED_DARK = {
    'COLORS': {
        'background': '#002B36',  # Dark blue-green
        'text': '#839496',        # Light gray
        'accent': '#073642',      # Darker blue-green
        'border': '1px solid #839496'  # Light gray border
    },
    'button_style': {
        'fontSize': '18px',
        'padding': '12px 24px',
        'backgroundColor': '#2AA198',
        'color': '#FDF6E3',
        'border': 'none',
        'borderRadius': '6px',
        'cursor': 'pointer',
        'boxShadow': '0 4px 8px rgba(0, 0, 0, 0.2)',
        'transition': 'background-color 0.3s ease'
    },
    'dropdown_style': {
        'width': '60%',
        'padding': '10px',
        'border': '1px solid #839496',
        'borderRadius': '6px',
        'backgroundColor': '#073642',
        'color': '#839496',
        'fontSize': '16px',
        'boxShadow': '0 2px 6px rgba(0,0,0,0.1)',
        'marginBottom': '12px'
    },
    'input_style': {
        'width': '60%',
        'padding': '10px',
        'border': '1px solid #839496',
        'borderRadius': '6px',
        'backgroundColor': '#073642',
        'color': '#839496',
        'fontSize': '16px',
        'boxShadow': '0 2px 6px rgba(0,0,0,0.05)',
        'marginBottom': '12px'
    },
    'date_picker_range_style': {
        'width': '60%',
        'padding': '10px',
        'border': '1px solid #839496',
        'borderRadius': '6px',
        'backgroundColor': '#073642',
        'color': '#839496',
        'fontSize': '16px',
        'boxShadow': '0 2px 6px rgba(0,0,0,0.1)',
        'marginBottom': '20px'
    }
}

# 4. Solarized Light
SOLARIZED_LIGHT = {
    'COLORS': {
        'background': '#FDF6E3',  # Light beige
        'text': '#657B83',        # Dark gray
        'accent': '#EEE8D5',      # Lighter beige
        'border': '1px solid #657B83'  # Dark gray border
    },
    'button_style': {
        'fontSize': '18px',
        'padding': '12px 24px',
        'backgroundColor': '#2AA198',
        'color': '#FDF6E3',
        'border': 'none',
        'borderRadius': '6px',
        'cursor': 'pointer',
        'boxShadow': '0 4px 8px rgba(0, 0, 0, 0.1)',
        'transition': 'background-color 0.3s ease'
    },
    'dropdown_style': {
        'width': '60%',
        'padding': '10px',
        'border': '1px solid #657B83',
        'borderRadius': '6px',
        'backgroundColor': '#EEE8D5',
        'color': '#657B83',
        'fontSize': '16px',
        'boxShadow': '0 2px 6px rgba(0,0,0,0.05)',
        'marginBottom': '12px'
    },
    'input_style': {
        'width': '60%',
        'padding': '10px',
        'border': '1px solid #657B83',
        'borderRadius': '6px',
        'backgroundColor': '#EEE8D5',
        'color': '#657B83',
        'fontSize': '16px',
        'boxShadow': '0 2px 6px rgba(0,0,0,0.05)',
        'marginBottom': '12px'
    },
    'date_picker_range_style': {
        'width': '60%',
        'padding': '10px',
        'border': '1px solid #657B83',
        'borderRadius': '6px',
        'backgroundColor': '#EEE8D5',
        'color': '#657B83',
        'fontSize': '16px',
        'boxShadow': '0 2px 6px rgba(0,0,0,0.05)',
        'marginBottom': '20px'
    }
}

# 5. Monokai
MONOKAI = {
    'COLORS': {
        'background': '#272822',  # Dark gray
        'text': '#F8F8F2',        # Off-white
        'accent': '#3E3D32',      # Darker gray
        'border': '1px solid #F8F8F2'  # Off-white border
    },
    'button_style': {
        'fontSize': '18px',
        'padding': '12px 24px',
        'backgroundColor': '#66D9EF',
        'color': '#272822',
        'border': 'none',
        'borderRadius': '6px',
        'cursor': 'pointer',
        'boxShadow': '0 4px 8px rgba(0, 0, 0, 0.2)',
        'transition': 'background-color 0.3s ease'
    },
    'dropdown_style': {
        'width': '60%',
        'padding': '10px',
        'border': '1px solid #F8F8F2',
        'borderRadius': '6px',
        'backgroundColor': '#3E3D32',
        'color': '#F8F8F2',
        'fontSize': '16px',
        'boxShadow': '0 2px 6px rgba(0,0,0,0.1)',
        'marginBottom': '12px'
    },
    'input_style': {
        'width': '60%',
        'padding': '10px',
        'border': '1px solid #F8F8F2',
        'borderRadius': '6px',
        'backgroundColor': '#3E3D32',
        'color': '#F8F8F2',
        'fontSize': '16px',
        'boxShadow': '0 2px 6px rgba(0,0,0,0.05)',
        'marginBottom': '12px'
    },
    'date_picker_range_style': {
        'width': '60%',
        'padding': '10px',
        'border': '1px solid #F8F8F2',
        'borderRadius': '6px',
        'backgroundColor': '#3E3D32',
        'color': '#F8F8F2',
        'fontSize': '16px',
        'boxShadow': '0 2px 6px rgba(0,0,0,0.1)',
        'marginBottom': '20px'
    }
}

# 6. Dracula
DRACULA = {
    'COLORS': {
        'background': '#282A36',  # Dark purple-gray
        'text': '#F8F8F2',        # Off-white
        'accent': '#44475A',      # Dark gray
        'border': '1px solid #6272A4'  # Light purple border
    },
    'button_style': {
        'fontSize': '18px',
        'padding': '12px 24px',
        'backgroundColor': '#BD93F9',
        'color': '#282A36',
        'border': 'none',
        'borderRadius': '6px',
        'cursor': 'pointer',
        'boxShadow': '0 4px 8px rgba(0, 0, 0, 0.2)',
        'transition': 'background-color 0.3s ease'
    },
    'dropdown_style': {
        'width': '60%',
        'padding': '10px',
        'border': '1px solid #6272A4',
        'borderRadius': '6px',
        'backgroundColor': '#44475A',
        'color': '#F8F8F2',
        'fontSize': '16px',
        'boxShadow': '0 2px 6px rgba(0,0,0,0.1)',
        'marginBottom': '12px'
    },
    'input_style': {
        'width': '60%',
        'padding': '10px',
        'border': '1px solid #6272A4',
        'borderRadius': '6px',
        'backgroundColor': '#44475A',
        'color': '#F8F8F2',
        'fontSize': '16px',
        'boxShadow': '0 2px 6px rgba(0,0,0,0.05)',
        'marginBottom': '12px'
    },
    'date_picker_range_style': {
        'width': '60%',
        'padding': '10px',
        'border': '1px solid #6272A4',
        'borderRadius': '6px',
        'backgroundColor': '#44475A',
        'color': '#F8F8F2',
        'fontSize': '16px',
        'boxShadow': '0 2px 6px rgba(0,0,0,0.1)',
        'marginBottom': '20px'
    }
}

# 7. Nord
NORD = {
    'COLORS': {
        'background': '#2E3440',  # Dark blue-gray
        'text': '#D8DEE9',        # Light gray
        'accent': '#3B4252',      # Darker blue-gray
        'border': '1px solid #4C566A'  # Medium gray border
    },
    'button_style': {
        'fontSize': '18px',
        'padding': '12px 24px',
        'backgroundColor': '#5E81AC',
        'color': '#2E3440',
        'border': 'none',
        'borderRadius': '6px',
        'cursor': 'pointer',
        'boxShadow': '0 4px 8px rgba(0, 0, 0, 0.2)',
        'transition': 'background-color 0.3s ease'
    },
    'dropdown_style': {
        'width': '60%',
        'padding': '10px',
        'border': '1px solid #4C566A',
        'borderRadius': '6px',
        'backgroundColor': '#3B4252',
        'color': '#D8DEE9',
        'fontSize': '16px',
        'boxShadow': '0 2px 6px rgba(0,0,0,0.1)',
        'marginBottom': '12px'
    },
    'input_style': {
        'width': '60%',
        'padding': '10px',
        'border': '1px solid #4C566A',
        'borderRadius': '6px',
        'backgroundColor': '#3B4252',
        'color': '#D8DEE9',
        'fontSize': '16px',
        'boxShadow': '0 2px 6px rgba(0,0,0,0.05)',
        'marginBottom': '12px'
    },
    'date_picker_range_style': {
        'width': '60%',
        'padding': '10px',
        'border': '1px solid #4C566A',
        'borderRadius': '6px',
        'backgroundColor': '#3B4252',
        'color': '#D8DEE9',
        'fontSize': '16px',
        'boxShadow': '0 2px 6px rgba(0,0,0,0.1)',
        'marginBottom': '20px'
    }
}

# 8. Gruvbox Dark
GRUVBOX_DARK = {
    'COLORS': {
        'background': '#282828',  # Dark brown
        'text': '#EBDBB2',        # Light beige
        'accent': '#3C3836',      # Darker brown
        'border': '1px solid #EBDBB2'  # Light beige border
    },
    'button_style': {
        'fontSize': '18px',
        'padding': '12px 24px',
        'backgroundColor': '#D79921',
        'color': '#282828',
        'border': 'none',
        'borderRadius': '6px',
        'cursor': 'pointer',
        'boxShadow': '0 4px 8px rgba(0, 0, 0, 0.2)',
        'transition': 'background-color 0.3s ease'
    },
    'dropdown_style': {
        'width': '60%',
        'padding': '10px',
        'border': '1px solid #EBDBB2',
        'borderRadius': '6px',
        'backgroundColor': '#3C3836',
        'color': '#EBDBB2',
        'fontSize': '16px',
        'boxShadow': '0 2px 6px rgba(0,0,0,0.1)',
        'marginBottom': '12px'
    },
    'input_style': {
        'width': '60%',
        'padding': '10px',
        'border': '1px solid #EBDBB2',
        'borderRadius': '6px',
        'backgroundColor': '#3C3836',
        'color': '#EBDBB2',
        'fontSize': '16px',
        'boxShadow': '0 2px 6px rgba(0,0,0,0.05)',
        'marginBottom': '12px'
    },
    'date_picker_range_style': {
        'width': '60%',
        'padding': '10px',
        'border': '1px solid #EBDBB2',
        'borderRadius': '6px',
        'backgroundColor': '#3C3836',
        'color': '#EBDBB2',
        'fontSize': '16px',
        'boxShadow': '0 2px 6px rgba(0,0,0,0.1)',
        'marginBottom': '20px'
    }
}

# 9. Gruvbox Light
GRUVBOX_LIGHT = {
    'COLORS': {
        'background': '#FBF1C7',  # Light yellow
        'text': '#3C3836',        # Dark brown
        'accent': '#EBDBB2',      # Lighter yellow
        'border': '1px solid #3C3836'  # Dark brown border
    },
    'button_style': {
        'fontSize': '18px',
        'padding': '12px 24px',
        'backgroundColor': '#D79921',
        'color': '#FBF1C7',
        'border': 'none',
        'borderRadius': '6px',
        'cursor': 'pointer',
        'boxShadow': '0 4px 8px rgba(0, 0, 0, 0.1)',
        'transition': 'background-color 0.3s ease'
    },
    'dropdown_style': {
        'width': '60%',
        'padding': '10px',
        'border': '1px solid #3C3836',
        'borderRadius': '6px',
        'backgroundColor': '#EBDBB2',
        'color': '#3C3836',
        'fontSize': '16px',
        'boxShadow': '0 2px 6px rgba(0,0,0,0.05)',
        'marginBottom': '12px'
    },
    'input_style': {
        'width': '60%',
        'padding': '10px',
        'border': '1px solid #3C3836',
        'borderRadius': '6px',
        'backgroundColor': '#EBDBB2',
        'color': '#3C3836',
        'fontSize': '16px',
        'boxShadow': '0 2px 6px rgba(0,0,0,0.05)',
        'marginBottom': '12px'
    },
    'date_picker_range_style': {
        'width': '60%',
        'padding': '10px',
        'border': '1px solid #3C3836',
        'borderRadius': '6px',
        'backgroundColor': '#EBDBB2',
        'color': '#3C3836',
        'fontSize': '16px',
        'boxShadow': '0 2px 6px rgba(0,0,0,0.05)',
        'marginBottom': '20px'
    }
}

# 10. One Dark
ONE_DARK = {
    'COLORS': {
        'background': '#282C34',  # Dark gray
        'text': '#ABB2BF',        # Light gray
        'accent': '#3E4451',      # Darker gray
        'border': '1px solid #ABB2BF'  # Light gray border
    },
    'button_style': {
        'fontSize': '18px',
        'padding': '12px 24px',
        'backgroundColor': '#61AFEF',
        'color': '#282C34',
        'border': 'none',
        'borderRadius': '6px',
        'cursor': 'pointer',
        'boxShadow': '0 4px 8px rgba(0, 0, 0, 0.2)',
        'transition': 'background-color 0.3s ease'
    },
    'dropdown_style': {
        'width': '60%',
        'padding': '10px',
        'border': '1px solid #ABB2BF',
        'borderRadius': '6px',
        'backgroundColor': '#3E4451',
        'color': '#ABB2BF',
        'fontSize': '16px',
        'boxShadow': '0 2px 6px rgba(0,0,0,0.1)',
        'marginBottom': '12px'
    },
    'input_style': {
        'width': '60%',
        'padding': '10px',
        'border': '1px solid #ABB2BF',
        'borderRadius': '6px',
        'backgroundColor': '#3E4451',
        'color': '#ABB2BF',
        'fontSize': '16px',
        'boxShadow': '0 2px 6px rgba(0,0,0,0.05)',
        'marginBottom': '12px'
    },
    'date_picker_range_style': {
        'width': '60%',
        'padding': '10px',
        'border': '1px solid #ABB2BF',
        'borderRadius': '6px',
        'backgroundColor': '#3E4451',
        'color': '#ABB2BF',
        'fontSize': '16px',
        'boxShadow': '0 2px 6px rgba(0,0,0,0.1)',
        'marginBottom': '20px'
    }
}

# 11. Isaac Theme
ISAAC_THEME = {
    'COLORS': {
        'background': '#121417',  # Graphite black
        'text': '#C9A32C',        # True gold
        'accent': '#1F2A30',      # Muted blue-gray
        'border': '1px solid #4DA8DA'  # Steel blue border
    },
    'button_style': {
        'fontSize': '18px',
        'padding': '12px 24px',
        'backgroundColor': '#2ECC71',  # Emerald green
        'color': '#121417',            # Graphite background
        'border': 'none',
        'borderRadius': '6px',
        'cursor': 'pointer',
        'boxShadow': '0 4px 8px rgba(46, 204, 113, 0.3)',
        'transition': 'background-color 0.3s ease',
        'fontFamily': 'Segoe UI, sans-serif'
    },
    'dropdown_style': {
        'width': '60%',
        'padding': '10px',
        'border': '1px solid #4DA8DA',
        'borderRadius': '6px',
        'backgroundColor': '#1F2A30',
        'color': '#C9A32C',
        'fontSize': '16px',
        'boxShadow': '0 2px 6px rgba(0,0,0,0.2)',
        'marginBottom': '12px',
        'fontFamily': 'Segoe UI, sans-serif'
    },
    'input_style': {
        'width': '60%',
        'padding': '10px',
        'border': '1px solid #4DA8DA',
        'borderRadius': '6px',
        'backgroundColor': '#1F2A30',
        'color': '#C9A32C',
        'fontSize': '16px',
        'boxShadow': '0 2px 6px rgba(0,0,0,0.15)',
        'marginBottom': '12px',
        'fontFamily': 'Segoe UI, sans-serif'
    },
    'date_picker_range_style': {
        'width': '60%',
        'padding': '10px',
        'border': '1px solid #4DA8DA',
        'borderRadius': '6px',
        'backgroundColor': '#1F2A30',
        'color': '#C9A32C',
        'fontSize': '16px',
        'boxShadow': '0 2px 6px rgba(0,0,0,0.2)',
        'marginBottom': '20px',
        'fontFamily': 'Segoe UI, sans-serif'
    }
}